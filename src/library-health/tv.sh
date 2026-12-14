#!/bin/sh
# TODO: trailer
# TODO: extras/
# TODO: extrafanart/
# TODO: unaccounted for files
FETCH_VIDEO_PROPERTIES=true
FETCH_METADATA=true
METADATA='movie.nfo banner.jpg clearart.png disc.png fanart.jpg landscape.jpg logo.png poster.jpg extras extrafanart'
METADATA='tvshow.nfo banner.jpg clearart.png fanart.jpg landscape.jpg logo.png poster.jpg'
# season-all-poster.jpg season01 season01-poster.jpg
# METADATA="${METADATA} subs Subs subtitles Subtitles"
# METADATA="${METADATA} extrathumbs"
# METADATA="${METADATA} cdart.png"
MOVIE_PATH='/mnt/tv/all'
cd "${MOVIE_PATH}" >/dev/null || exit 1
HEADERS='title,season,extension'
if "${FETCH_VIDEO_PROPERTIES}"; then
    HEADERS="${HEADERS},audio,video,width,height"
fi
if "${FETCH_METADATA}"; then
    HEADERS="${HEADERS},movie.ext?"
    for file in ${METADATA}; do
        HEADERS="${HEADERS},${file}?"
    done
fi
echo "${HEADERS}"
for directory in *
do
    cd "${directory}" >/dev/null || continue
    # echo "${directory},$(find . -mindepth 1 -maxdepth 1 -type d -iregex '.*s.*[0-9]+$' | tr '\n' ',')"
    for season in $(find . -mindepth 1 -maxdepth 1 -type d -iregex '.*s.*[0-9]+$')
    do
        cd "${season}" >/dev/null || continue 1
        largest_file=$(ls -S1 | head -1)
        extension=$(echo "${largest_file}" | sed 's/^.*\.//')
        row="${directory},${season},${extension}"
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
            # this doesn't work...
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
        echo "${row}"
        cd - >/dev/null || exit 1
    done
    cd "${MOVIE_PATH}" >/dev/null || exit 1
done
