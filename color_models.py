# ------------------------
# Barevné převody mezi různými barevnými prostory.
# RGB je považováno za centrální reprezentaci.
# Všechny hodnoty RGB jsou normalizované do <0,1>.
# ------------------------

import math

# =================================================
# RGB <-> CMY
# =================================================

def rgb_to_cmy(r, g, b):
    return 1 - r, 1 - g, 1 - b


def cmy_to_rgb(c, m, y):
    return 1 - c, 1 - m, 1 - y


# =================================================
# RGB <-> HSV
# =================================================

def rgb_to_hsv(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    diff = mx - mn

    if diff == 0:
        h = 0
    elif mx == r:
        h = (60 * ((g - b) / diff) + 360) % 360
    elif mx == g:
        h = 60 * ((b - r) / diff) + 120
    else:
        h = 60 * ((r - g) / diff) + 240

    s = 0 if mx == 0 else diff / mx
    v = mx
    return h, s, v


def hsv_to_rgb(h, s, v):
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c

    if h < 60:
        rp, gp, bp = c, x, 0
    elif h < 120:
        rp, gp, bp = x, c, 0
    elif h < 180:
        rp, gp, bp = 0, c, x
    elif h < 240:
        rp, gp, bp = 0, x, c
    elif h < 300:
        rp, gp, bp = x, 0, c
    else:
        rp, gp, bp = c, 0, x

    return rp + m, gp + m, bp + m


# =================================================
# RGB <-> HSL
# =================================================

def rgb_to_hsl(r, g, b):
    mx, mn = max(r, g, b), min(r, g, b)
    diff = mx - mn
    l = (mx + mn) / 2

    if diff == 0:
        h = s = 0
    else:
        s = diff / (1 - abs(2 * l - 1))
        if mx == r:
            h = (60 * ((g - b) / diff) + 360) % 360
        elif mx == g:
            h = 60 * ((b - r) / diff) + 120
        else:
            h = 60 * ((r - g) / diff) + 240

    return h, s, l


def hsl_to_rgb(h, s, l):
    c = (1 - abs(2*l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2

    if h < 60:
        rp, gp, bp = c, x, 0
    elif h < 120:
        rp, gp, bp = x, c, 0
    elif h < 180:
        rp, gp, bp = 0, c, x
    elif h < 240:
        rp, gp, bp = 0, x, c
    elif h < 300:
        rp, gp, bp = x, 0, c
    else:
        rp, gp, bp = c, 0, x

    return rp + m, gp + m, bp + m


# =================================================
# RGB <-> YUV
# =================================================

def rgb_to_yuv(r, g, b):
    y = 0.299*r + 0.587*g + 0.114*b
    u = -0.147*r - 0.289*g + 0.436*b
    v = 0.615*r - 0.515*g - 0.100*b
    return y, u, v


def yuv_to_rgb(y, u, v):
    r = y + 1.140*v
    g = y - 0.395*u - 0.581*v
    b = y + 2.032*u
    return r, g, b


# =================================================
# RGB <-> YIQ
# =================================================

def rgb_to_yiq(r, g, b):
    y = 0.299*r + 0.587*g + 0.114*b
    i = 0.596*r - 0.274*g - 0.322*b
    q = 0.211*r - 0.523*g + 0.312*b
    return y, i, q


def yiq_to_rgb(y, i, q):
    r = y + 0.956*i + 0.621*q
    g = y - 0.272*i - 0.647*q
    b = y - 1.106*i + 1.703*q
    return r, g, b


# =================================================
# RGB <-> YCbCr
# =================================================

def rgb_to_ycbcr(r, g, b):
    y = 0.299*r + 0.587*g + 0.114*b
    cb = 0.564*(b - y)
    cr = 0.713*(r - y)
    return y, cb, cr


def ycbcr_to_rgb(y, cb, cr):
    r = y + 1.403*cr
    g = y - 0.344*cb - 0.714*cr
    b = y + 1.773*cb
    return r, g, b
