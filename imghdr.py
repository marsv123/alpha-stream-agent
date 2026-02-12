#
# imghdr.py
#
# Author:    Jeffery Yasskin
# Copyright: 2001-2002, 2004-2006, 2010-2012, 2014, 2017, 2019-2020 by Python
#            Software Foundation; All Rights Reserved
#
"""Recognize image file formats based on their first few bytes."""

from os import PathLike

__all__ = ["what"]

# Each function in this module takes a file-like object and returns a
# string indicating the image type.  If the file-like object is not
# positioned at the beginning of the file, the function will fail.
# In addition, if the file is not an image of the specified type, the
# function will fail.

def what(file, h=None):
    """Reads a file's header and returns a string indicating the image type."""
    f = None
    try:
        if h is None:
            if isinstance(file, (str, PathLike)):
                f = open(file, 'rb')
                h = f.read(32)
            else:
                location = file.tell()
                h = file.read(32)
                file.seek(location)
        for tf in tests:
            res = tf(h, f)
            if res:
                return res
    finally:
        if f:
            f.close()
    return None

#
# GIF
#

def test_gif(h, f):
    """GIF ('G', 'I', 'F', '8', '7', 'a') or ('G', 'I', 'F', '8', '9', 'a')."""
    if h[:6] in (b'GIF87a', b'GIF89a'):
        return 'gif'
    return None

#
# TIFF
#

def test_tiff(h, f):
    """TIFF ('I', 'I', *, 0) or ('M', 'M', 0, *)."""
    if h[:2] in (b'II', b'MM'):
        # Valid TIFF header starts with 'II' or 'MM'
        # followed by a 2-byte version number
        return 'tiff'
    return None

#
# JPEG
#

def test_jpeg(h, f):
    """JPEG data."""
    if h[6:10] in (b'JFIF', b'Exif'):
        return 'jpeg'
    return None

#
# PNG
#

def test_png(h, f):
    """PNG."""
    if h.startswith(b'\211PNG\r\n\032\n'):
        return 'png'
    return None

#
# WEBP
#
def test_webp(h, f):
    """WebP."""
    if h.startswith(b'RIFF') and h[8:12] == b'WEBP':
        return 'webp'
    return None

#
# All tests.
#

tests = [test_gif, test_tiff, test_jpeg, test_png, test_webp]