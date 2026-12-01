"""Create the audition header with the one startup safety repair."""
import hashlib
from pathlib import Path
import sys

frozen = Path(__file__).with_name('frozen') / 'capricorn_loc.h'
pin = 'd90a0d004b6a991f53e3f7a0eebabc19f65205a58bd19489222ea3ab41783374'


def active_header():
    data = frozen.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError('Frozen PR87 kernel changed')
    text = data.decode()
    old = 'registerTarget_(std::clamp(amount,0.f,1.f))'
    if text.count(old) != 1:
        raise ValueError('Unexpected constructor')
    return text.replace(old, 'registerTarget_(std::isnan(amount) ? 1.f : std::clamp(amount,0.f,1.f))')


if __name__ == '__main__':
    Path(sys.argv[1]).write_text(active_header())
