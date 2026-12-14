#!/bin/sh
# TODO: trailer
# TODO: extras/
# TODO: extrafanart/
# TODO: unaccounted for files
FETCH_VIDEO_PROPERTIES=true
FETCH_METADATA=true
METADATA='movie.nfo banner.jpg clearart.png disc.png fanart.jpg landscape.jpg logo.png poster.jpg extras extrafanart'
METADATA="${METADATA} subs Subs subtitles Subtitles"
METADATA="${METADATA} extrathumbs"
METADATA="${METADATA} cdart.png"
MOVIE_PATH='/mnt/movies/all'
cd "${MOVIE_PATH}" >/dev/null || exit 1
HEADERS='title,container'
if "${FETCH_VIDEO_PROPERTIES}"; then
    HEADERS="${HEADERS},audio,video,width,height"
fi
if "${FETCH_METADATA}"; then
    HEADERS="${HEADERS},movie.ext?"
    for file in ${METADATA}; do
        HEADERS="${HEADERS},${file}?"
    done
    HEADERS="${HEADERS},extra_files"
fi
echo "${HEADERS}"
for directory in *
do
    cd "${directory}" >/dev/null || continue
    largest_file=$(ls -S1 | head -1)
    extension=$(echo "${largest_file}" | sed 's/^.*\.//')
    row="${directory},${extension}"
    if "${FETCH_VIDEO_PROPERTIES}"; then
        metadata_video=$(ffprobe \
            -v error \
            -select_streams v:0 \
            -show_entries stream=codec_name,width,height \
            -of csv=p=0 \
            "${largest_file}" \
        ;)
        metadata_audio=$(ffprobe \
            -v error \
            -select_streams a:0 \
            -show_entries stream=codec_name \
            -of csv=p=0 \
            "${largest_file}" \
        ;)
        row="${row},${metadata_audio},${metadata_video}"
    fi
    if "${FETCH_METADATA}"; then
        row="${row},$(echo "${largest_file}" | grep '^movie' >/dev/null && echo 1 || echo 0)"
        for file in ${METADATA}; do
            if [ -e "${file}" ]; then
                result='1'
            else
                result='0'
            fi
            row="${row},${result}"
        done
    fi
    allowed="${largest_file} ${METADATA}"
    extra_files=''
    for file in *; do
        if echo "${allowed}" | grep "${file}" >/dev/null; then
            continue
        fi
        if echo "${file}" | grep '^\(movie-\)\?trailer\..\+' >/dev/null; then
            continue
        fi
        if echo "${file}" | grep '.*\.\(sub\|idx\|srt\|rar\)$' >/dev/null; then
            continue
        fi
        if echo "${file}" | grep '.*\.\(par2\|PAR2\)$' >/dev/null; then
            continue
        fi
        if echo "${file}" | grep '.*\.\(sfv\|smi\|txt\)$' >/dev/null; then
            continue
        fi
        if echo "${file}" | grep '.*\(cd\|part\|disc\|disk\)[0-9]\..*$' >/dev/null; then
            continue
        fi
        # .*\.sub .*\.idx .*\.srt trra
        extra_files="${extra_files},${file}"
    done
    extra_files=$(echo "${extra_files}" | sed 's/^[ ,]\+//; s/[ ,]\+$//;')
    row="${row},${extra_files}"
    echo "${row}"
    cd - >/dev/null || exit 1
    # break
done
