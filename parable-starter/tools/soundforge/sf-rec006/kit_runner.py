"""Build host launcher from the pinned PR100 runner, preserving flash operations."""
import hashlib
import sys


def runner(prior004, prior005):
    expected = 'a7790183a1c6e5e991a499c3b2b33dc4651972347cba67c857bcb1a7a30de8a0'
    if hashlib.sha256((prior005 / 'runner.py').read_bytes()).hexdigest() != expected:
        raise RuntimeError('PR100 runner changed')
    sys.path.insert(0, str(prior005))
    from runner import runner as previous
    from variant import one
    s = previous(prior004).replace('klon_compare.bin', 'klon_structure.bin')
    s = one(s, "ENGINES = ('bypass', 'baseline', 'optimized', 'profile')",
            "ENGINES = ('ordered', 'structured', 'ordered_profile', 'structured_profile')")
    s = one(s, 'list(range(18)) + list(range(27, 36))',
            'list(range(9)) + list(range(18, 27))')
    s = one(s, 'and profiles == 9,', 'and profiles == (18 if fast_ok else 9),')
    s = one(s, 'ids[rows-1] == 27 + profiles', 'ids[rows-1] == 18 + profiles')
    s = one(s, "int(fields['engine']) == expected // 9", "int(fields['engine']) == 1 + expected // 9")
    s = one(s, 'ENGINES[engine]', 'ENGINES[engine - 1]')
    s = one(s, "                fast_ok = identity['null_mismatches'] == '0'",
            """                peak = int(identity['null_peak_ppb'])
                ratio = int(identity['null_ratio_ppm'])
                rail = int(identity['rail_diff'])
                fast_ok = identity['null_mismatches'] == '0' and peak <= 10000 and ratio <= 100
                print('Target null peak {} ppb, relative RMS {} ppm, rail-count differences in {} cases'
                      .format(peak, ratio, rail))""")
    return s.replace('Optimized mode', 'Structured mode').replace(
        'Baseline and attribution', 'Ordered baseline and attribution').replace(
        'baseline/optimized', 'ordered/structured')
