"""Validate and normalize supported public video links. Never fetch any URL."""
import re
from urllib.parse import urlsplit, urlunsplit, parse_qs
from ..config import settings
from .errors import ViralError


def video_link(value):
    try:
        if any(ord(c) < 33 or ord(c) == 127 for c in value):
            raise ValueError()
        p = urlsplit(value)
        if p.scheme != 'https' or p.username or p.password or p.port is not None:
            raise ValueError()
        host = (p.hostname or '').lower()
        path = p.path.rstrip('/')
        query = ''
        if settings().environment == 'test' and host == 'mock.invalid':
            return value, 'instagram'
        if host in ('youtube.com', 'www.youtube.com', 'm.youtube.com', 'youtu.be'):
            from ..editorialpro.youtube import video_id, BoundaryError
            try:
                return 'https://www.youtube.com/watch?v=' + video_id(value), 'youtube'
            except BoundaryError:
                raise ValueError() from None
        if host in ('x.com','www.x.com','mobile.x.com','twitter.com','www.twitter.com','mobile.twitter.com') and re.fullmatch(r'/[A-Za-z0-9_]+/status/[0-9]+(?:/video/[0-9]+)?', path):
            host, platform = 'x.com', 'twitter'
        elif host in ('instagram.com', 'www.instagram.com') and re.fullmatch(r'/(?:reel|reels|p)/[A-Za-z0-9_-]+', path):
            host, platform = 'www.instagram.com', 'instagram'
        elif host in ('tiktok.com', 'www.tiktok.com') and re.fullmatch(r'/@[A-Za-z0-9_.-]+/video/[0-9]+', path):
            host, platform = 'www.tiktok.com', 'tiktok'
        elif host in ('vm.tiktok.com', 'vt.tiktok.com') and re.fullmatch(r'/[A-Za-z0-9_-]+', path):
            platform = 'tiktok'
        elif host in ('facebook.com', 'www.facebook.com', 'm.facebook.com'):
            if path == '/watch':
                ids = parse_qs(p.query).get('v', [])
                if len(ids) != 1 or not re.fullmatch(r'[0-9]+', ids[0]):
                    raise ValueError()
                query = 'v=' + ids[0]
            elif not re.fullmatch(r'/(?:reel/[0-9]+|[A-Za-z0-9_.-]+/videos/[0-9]+|share/(?:r|v)/[A-Za-z0-9_-]+)', path):
                raise ValueError()
            host, platform = 'www.facebook.com', 'facebook'
        elif host == 'fb.watch' and re.fullmatch(r'/[A-Za-z0-9_-]+', path):
            platform = 'facebook'
        else:
            raise ValueError()
        return urlunsplit(('https', host, path + '/', query, '')), platform
    except (ValueError, TypeError):
        raise ViralError('supported_public_video_link_required') from None
