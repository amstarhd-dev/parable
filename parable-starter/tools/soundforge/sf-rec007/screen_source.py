"""Replay the complete PR102 corpus against both relevant numerical references."""
import argparse
from pathlib import Path

SCREEN = Path(__file__).with_name('screen_comparison.inc')


def generate(prior, output):
    original = prior.read_text()
    start = original.index('template<class Input>')
    end = original.index('void print(', start)
    text = original[:start] + SCREEN.read_text() + original[end:]
    text = text.replace('argc==2', 'argc==3')
    text = text.replace('const auto input=lab::read(argv[1]);',
                        '''approved = std::string(argv[2]) == "approved";
    lab::require(approved || std::string(argv[2]) == "structured", "Wrong reference");
    const auto input=lab::read(argv[1]);''')
    output.write_text(text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('prior', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    generate(args.prior, args.output)
