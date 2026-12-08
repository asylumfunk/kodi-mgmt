#!/usr/bin/env python
import json
import os
import sys

import requests


class Cache:
    XDG_CACHE_HOME = os.environ.get('XDG_CACHE_HOME', os.path.join(os.environ.get('HOME', '~'), '.cache'))
    CACHE_APP = os.path.join(XDG_CACHE_HOME, 'kodi-library')

    def __init__(self, duration_seconds=None):
        duration_seconds = duration_seconds or 60 * 60 * 24
        self.duration_seconds = duration_seconds
        if not os.path.exists(self.CACHE_APP):
            os.mkdir(self.CACHE_APP)
        self.data = {}

    def get(self, key, default=None):
        value = self.data.get(key, default)
        if value is not None:
            return value
        cache_file_path = os.path.join(self.CACHE_APP, os.path.extsep.join([key, 'json']))
        try:
            with open(cache_file_path, 'r') as cache_file:
                value = json.load(cache_file)
        except FileNotFoundError:
            pass
        if value is not None:
            self.data[key] = value
            return value
        return value

    def set(self, key, value):
        self.data[key] = value
        cache_file_path = os.path.join(self.CACHE_APP, os.path.extsep.join([key, 'json']))
        with open(cache_file_path, 'w') as cache_file:
            json.dump(value, cache_file)


class JsonApi:

    VERSION = '2.0'
    HEADERS = {
        'Content-Type': 'application/json',
        'User-Agent': 'python-kodi',  # TODO
    }

    def __init__(self, host, port, username, password):
        self.protocol = 'http'
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.request_id = 1
        self.cache = Cache()

    @property
    def url(self):
        string = "{protocol}://{host}:{port}/jsonrpc".format(
            protocol=self.protocol,
            host=self.host,
            port=self.port,
        )
        return string

    def execute(self, method, *args, **kwargs):
        args = []
        data =  {
            'jsonrpc': self.VERSION,
            'id': self.request_id,
            'method': method,
            'params': kwargs,
        }
        self.request_id += 1
        cache_kwargs = dict(data['params'])
        del(cache_kwargs['properties'])
        cache_key = "{method}?params={kwargs}".format(
            method=method,
            kwargs=cache_kwargs,
        )
        cache_copy = self.cache.get(cache_key)
        if cache_copy is not None:
            return cache_copy
        values = json.dumps(data)
        response = requests.post(
            self.url,
            values.encode('utf-8'),
            headers=self.HEADERS,
            auth=(self.username, self.password),
        )
        response = response.json()
        try:
            result = response['result']
        except KeyError:
            print("ERROR", response)
            raise
        self.cache.set(cache_key, result)
        return result


class Item_Fields_Base(dict):
    pass


class VideoLibrary(list):
    def __init__(self, api):
        self.api = api
        self.subset = None

    @property
    def movies(self):
        limits = {'start': 0, 'end': 2}
        limits = {}
        _movies = self.GetMovies(limits)
        for movie in _movies:
            if self.subset is None:
                yield movie
            elif movie.url in self.subset:
                yield movie

    def reduce_movies(self, key=None):
        if not key:
            return len(self.movies)
        values = set()
        counts = {}
        for movie in self.movies:
            value = movie.get(key, None)
            if not isinstance(value, (list, tuple, set)):
                value = [value,]
            for _value in value:
                if _value not in counts:
                    counts[_value] = 0
                counts[_value] += 1
                values.add(_value)
        counts = [
            (value, key)
            for key, value in counts.items()
        ]
        counts = sorted(counts)
        return counts

    def map_movies(self, lhs, op, rhs):
        """
        =
        ==
        ^=
        ^==
        =^
        ==^
        """
        for movie in self.movies:
            if op == '=':
                _lhs = movie.get(lhs)
                if not isinstance(_lhs, list):
                    _lhs = [_lhs,]
                for __lhs in _lhs:
                    if __lhs == rhs:
                        yield movie
                        continue

    def GetMovies(self, limits=None):
        method = 'VideoLibrary.GetMovies'
        limits = limits or {
            'start': 0,
        }
        result = self.api.execute(method,
            properties=Video_Fields_Movie.keys,
            limits=limits,
            # sort
            # filter
        )
        movies = result['movies']
        self._movies = []
        for movie in movies:
            _movie = Video_Fields_Movie(movie)
            self._movies.append(_movie)
            yield _movie


class Video_Fields_Movie(Item_Fields_Base):
    keys = (
        "title",
        "genre",
        "year",
        "rating",
        "director",
        "trailer",
        "tagline",
        "plot",
        "plotoutline",
        "originaltitle",
        "lastplayed",
        "playcount",
        "writer",
        "studio",
        "mpaa",
        "cast",
        "country",
        "imdbnumber",
        "runtime",
        "set",
        "showlink",
        "streamdetails",
        "top250",
        "votes",
        "fanart",
        "thumbnail",
        "file",
        "sorttitle",
        "resume",
        "setid",
        "dateadded",
        "tag",
    )

    def __init__(self, data):
        super().__init__(data)

    @property
    def url(self):
        host = os.environ['KODI_LIBRARY_HOST']
        port = os.environ['KODI_LIBRARY_PORT']
        string = "{protocol}://{host}:{port}/jsonrpc/{method}?{params}".format(
            protocol='kodi',
            host=host,
            port=port,
            method='VideoLibrary.GetMovieDetails',
            params='&'.join(
                '='.join([kvp[0], str(kvp[1])])
                for kvp in (
                    ('movieid', self['movieid']),
                )
            ),
        )
        return string


def main__list():
    host = os.environ['KODI_LIBRARY_HOST']
    port = os.environ['KODI_LIBRARY_PORT']
    user = os.environ['KODI_LIBRARY_USER']
    password = os.environ['KODI_LIBRARY_PASS']
    json_api = JsonApi(host, port, user, password)
    library = VideoLibrary(json_api)
    lines = []
    if not sys.stdin.isatty():
        with open(0, mode='r', encoding='utf8', newline='\n') as stdin:
            lines = stdin.readlines()
        lines = '\n'.join(lines).split('\0')
        if lines[-1] == '':
            lines = lines[:-1]
        print("COUNT", len(lines))
        library.subset = lines
    else:
        library.subset = None
    movies = library.map_movies('genre', '=', 'Zombies')
    movies = library.movies
    for movie in movies:
        lines.append(movie.url)
    # counts = library.reduce_movies('genre')
    # print(len(list(movies)))
    # print(counts)
    if not sys.stdout.isatty():
        end = '\0'
    else:
        end = '\n'
    for line in lines:
        print(line, end=end)


if __name__ == '__main__':
    main__list()
