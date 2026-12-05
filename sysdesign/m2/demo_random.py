"""Worked example for the random module (step 2.4b). A scratch demo, not part of your build.

Run it from sysdesign/:   python3 -m m2.demo_random
The job here is different from your build: a flaky door that jams with probability p. Expected output is in the comments
(the exact counts depend on the seed, so only the shape matters: they hover around the expected value).
"""
import random

rng = random.Random(7)          # your own generator, started from a seed; a fixed seed makes a run repeatable
print(rng.random())             # a float in [0.0, 1.0): any value there is (nearly) equally likely
print(rng.random())             # the next one in the sequence

again = random.Random(7)        # same seed -> the same sequence, which is how you replay a failing run
print(again.random())           # prints the same number as the very first line above

# "Happens with probability p" is written  rng.random() < p
#   p = 0.0 never happens (nothing is below 0.0); p = 1.0 always happens (everything is below 1.0).
p = 0.3
jams = sum(1 for _ in range(10_000) if rng.random() < p)
print(jams)                     # about 3000: out of 10,000 tries, roughly 30% jam (a typical run lands within about +-100)

# Two independent draws: the chance that BOTH happen is p * p, not p.
both = sum(1 for _ in range(10_000) if rng.random() < p and rng.random() < p)
print(both)                     # about 900: 0.3 * 0.3 = 0.09 of 10,000

# A second use of the same generator continues the sequence; it does not restart it.
a = [rng.random() for _ in range(3)]
b = [rng.random() for _ in range(3)]
print(a == b)                   # False

# Why not the module-level random.random()? It shares ONE hidden generator across the whole program, so you cannot give
# one part of the program its own repeatable sequence. random.Random(seed) gives each part its own.
