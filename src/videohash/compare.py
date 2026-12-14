#!/usr/bin/env python
import hashlib
import os
import sqlite3
import sys

from videohash import VideoHash


DATABASE = 'hash.db'
VIDEO_EXTENSIONS = (
    '.mkv',
    '.avi',
)


class HashDb:

    def __init__(self, db_path=None):
        self.path = db_path or DATABASE
        if not os.path.exists(self.path):
            self._create()

    def add(self, video_file, name=None):
        with sqlite3.connect(self.path) as connection:
            cursor = connection.cursor()
            cursor.execute("""
                INSERT INTO
                    files (
                        path,
                        bytes,
                        phash,
                        sha1sum,
                        duration,
                        name
                    )
                    VALUES (
                        ?,
                        ?,
                        ?,
                        ?,
                        ?,
                        ?
                    )
                ;
            """, (
                video_file.path,
                video_file.bytes,
                video_file.phash.hash_hex,
                video_file.sha1sum,
                video_file.phash.video_duration,
                name,
            ))

    def _create(self):
        connection = None
        try:
            connection = sqlite3.connect(self.path)
            cursor = connection.cursor()
            cursor.execute("""
                CREATE TABLE
                    files (
                        path TEXT NOT NULL,
                        bytes INT NOT NULL,
                        phash TEXT NULL,
                        sha1sum TEXT NOT NULL,
                        duration TEXT NOT NULL,
                        name TEXT NULL,
                        created DATETIME DEFAULT current_timestamp
                    )
                ;
            """)
        except sqlite3.Error as error:
            print(error)
        finally:
            if connection:
                connection.close()

    def matches(self, video_file, mode=None):
        mode = mode or 'exact'
        if mode == 'exact':
            if not any(self.matches_size(video_file)):
                return False
            if not any(self.matches_sha1sum(video_file)):
                return False
        elif mode == 'like':
            if not any(self.matches_phash(video_file)):
                return False
            if not any(self.matches_sha1sum(video_file)):
                return False
        else:
            return False
        return True

    def matches_size(self, video_file):
        with sqlite3.connect(self.path) as connection:
            cursor = connection.cursor()
            results = cursor.execute("""
                SELECT
                    path,
                    bytes,
                    phash,
                    sha1sum,
                    duration,
                    name,
                    created
                FROM
                    files
                WHERE
                    bytes = ?
                ;
            """, (
                video_file.bytes,
            ))
            for result in results.fetchall():
                yield result

    def matches_duration(self, video_file):
        with sqlite3.connect(self.path) as connection:
            cursor = connection.cursor()
            results = cursor.execute("""
                SELECT
                    path,
                    bytes,
                    phash,
                    sha1sum,
                    duration,
                    name,
                    created
                FROM
                    files
                WHERE
                    duration = ?
                ;
            """, (
                video_file.phash.video_duration,
            ))
            for result in results.fetchall():
                yield result

    def matches_sha1sum(self, video_file):
        with sqlite3.connect(self.path) as connection:
            cursor = connection.cursor()
            results = cursor.execute("""
                SELECT
                    path,
                    bytes,
                    phash,
                    sha1sum,
                    duration,
                    name,
                    created
                FROM
                    files
                WHERE
                    sha1sum = ?
                ;
            """, (
                video_file.sha1sum,
            ))
            for result in results.fetchall():
                yield result

    def matches_phash(self, video_file):
        with sqlite3.connect(self.path) as connection:
            cursor = connection.cursor()
            results = cursor.execute("""
                SELECT
                    path,
                    bytes,
                    phash,
                    sha1sum,
                    duration,
                    name,
                    created
                FROM
                    files
                WHERE
                    phash = ?
                ;
            """, (
                video_file.phash.hash_hex,
            ))
            for result in results.fetchall():
                yield result


class VideoFile:

    _DIGEST_BUFFER_SIZE = 65536

    def __init__(self, video_path):
        self.path = video_path
        self._bytes = None
        self._hash = None
        self._sha1sum = None

    @property
    def bytes(self):
        if self._bytes is None:
            stats = os.stat(self.path)
            self._bytes = stats.st_size
        return self._bytes

    @property
    def phash(self):
        if self._hash is None:
            self._hash = VideoHash(path=self.path)
        return self._hash

    @property
    def sha1sum(self):
        if self._sha1sum is None:
            sha1 = hashlib.sha1()
            with open(self.path, 'rb') as stream:
                while True:
                    data = stream.read(self._DIGEST_BUFFER_SIZE)
                    if not data:
                        break
                    sha1.update(data)
            self._sha1sum = sha1.hexdigest()
        return self._sha1sum


def main():
    paths = sys.argv[1:]
    hashdb = HashDb()
    for video_path in find_videos(paths):
        video_file = VideoFile(video_path)
        # print(video_file.path, 'BYTES', video_file.bytes)
        # print(video_file.path, 'SHA1SUM', video_file.sha1sum)
        # _hash = video_file.phash
        # print(video_file.path, 'HASH', _hash.hash)
        # print(video_file.path, 'HEX', _hash.hash_hex)
        # print(video_file.path, 'DURATION', _hash.video_duration)
        # print(_hash.collage_path)
        # matches = hashdb.matches_phash(video_file)
        # matches = tuple(matches)
        # if any(matches):
        #     print('FOO', matches)
        if hashdb.matches(video_file, mode='like'):
            print(video_file.path)
        hashdb.add(video_file)


def is_video_path(file_path):
    match = any([
        file_path.endswith(extension)
        for extension in VIDEO_EXTENSIONS
    ])
    return match


def find_videos(paths=None):
    if paths is None:
        paths = [ '.' ]
    for path in paths:
        for root, dirs, files in os.walk(path):
            for _file in files:
                if is_video_path(_file):
                    full_path = os.path.join(root, _file)
                    full_path = os.path.abspath(full_path)
                    yield full_path


if __name__ == '__main__':
    main()
