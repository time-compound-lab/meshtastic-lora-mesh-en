"""How far LoRa will reach"""
import math

# Speed of light (m/s)
C = 299_792_458.0
# Frequency (MHz)
F = 908.75
# Wavelength (m)
LAM = C / (F * 1e6)
# One foot and one mile, in meters
FT = 0.3048
MI = 1609.344

# Bandwidth (kHz), spreading factor,
# and the x in coding rate 4/x
PRESETS = {
    "ShortTurbo": (500, 7, 5),
    "MediumTurbo": (500, 9, 5),
    "LongTurbo": (500, 11, 8),
    "ShortFast": (250, 7, 5),
    "ShortSlow": (250, 8, 5),
    "MediumFast": (250, 9, 5),
    "MediumSlow": (250, 10, 5),
    "LongFast": (250, 11, 5),
    "LongModerate": (125, 11, 8),
    "LongSlow": (125, 12, 8),
}


def dbm(mw):
    """Convert milliwatts to dBm"""
    return 10 * math.log10(mw)


def airtime(nbytes, bw, sf, cr, preamble=16):
    """Seconds on the air (Semtech)"""
    ts = 2**sf / (bw * 1000)
    de = 1 if ts > 0.016 else 0
    bits = 8 * nbytes - 4 * sf + 44
    x = bits / (4 * (sf - 2 * de))
    n = 8 + max(math.ceil(x) * cr, 0)
    return (preamble + 4.25 + n) * ts


def sensitivity(bw, sf, nf=6.0):
    """Weakest signal it reads (dBm)"""
    # nf: noise the receiver adds
    snr = 10 - 2.5 * sf
    noise = -174 + 10 * math.log10(bw * 1000)
    return noise + nf + snr


def free_space(d):
    """Clear-view loss (dB), d in m"""
    return 20 * math.log10(4 * math.pi * d / LAM)


def two_ray(d, h1, h2):
    """Loss over flat ground (dB)"""
    ground = 20 * math.log10(d * d / (h1 * h2))
    return max(free_space(d), ground)


def reach(loss_db, h1=None, h2=None):
    """Distance (m) for a given loss"""
    d_free = LAM / (4 * math.pi) * 10**(loss_db / 20)
    if h1 is None:
        return d_free
    gain = 20 * math.log10(h1 * h2)
    return min(d_free, 10 ** ((loss_db + gain) / 40))


def horizon(h1, h2):
    """Farthest line of sight (m)"""
    # Earth's radius x 4/3 (bending)
    re = 4 / 3 * 6_371_000
    a, b = math.sqrt(h1), math.sqrt(h2)
    return math.sqrt(2 * re) * (a + b)


def fresnel(d1, d2):
    """Radius (m) of the bulge"""
    # d1, d2: meters from each end
    return math.sqrt(LAM * d1 * d2 / (d1 + d2))


def knife_edge(h, d1, d2):
    """Loss (dB) over a ridge"""
    # h: meters above the line
    v = h * math.sqrt(2 / LAM * (1 / d1 + 1 / d2))
    if v <= -0.78:
        return 0.0
    u = v - 0.1
    x = math.sqrt(u * u + 1) + u
    return 6.9 + 20 * math.log10(x)


def woods(d, gamma=0.17, am=26.5):
    """Loss (dB) in d (m) of forest"""
    return am * (1 - math.exp(-d * gamma / am))


def street(loss_db):
    """City street, half the time"""
    return 10 ** ((loss_db - 74.85) / 27.5)


def forest_path(loss_db):
    """Forest path, half the time"""
    return 10 ** ((loss_db - 95.52) / 20.3)


def beach(loss_db):
    """Beach, half the time (m)"""
    return 10 ** ((loss_db - 43.96) / 36.2)


# Discounts (dB): open, closed-in
OPEN = 30
CLOSED = 50


def left(mw, preset, loss_db, discount=OPEN):
    """What is left (dB)"""
    # 15+: likely. 0 to 15: even odds
    bw, sf, cr = PRESETS[preset]
    budget = dbm(mw) - sensitivity(bw, sf)
    return budget - loss_db - discount


if __name__ == "__main__":
    # 18 mW, two ridges 3 miles apart
    ridge = left(18, "LongTurbo", free_space(3 * MI))
    print("Ridge, 3 miles:", round(ridge, 1), "dB")
    # Town, both at 5 ft, 1/4 mile
    loss = two_ray(0.25 * MI, 5 * FT, 5 * FT)
    town = left(18, "LongTurbo", loss, CLOSED)
    print("Town, 1/4 mile:", round(town, 1), "dB")
    # 20 letters (22 + 20 bytes)
    for name, (bw, sf, cr) in PRESETS.items():
        t = airtime(42, bw, sf, cr)
        print(f"{name}: {t:.2f} s")
