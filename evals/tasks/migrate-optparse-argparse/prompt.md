Our `wordstat.py` command line tool still uses optparse. We're standardizing all our tools on argparse, so please move it over to argparse.

Lots of people call this tool from their own scripts, so nothing may change for them: the same options (long and short), the same defaults, the same output and the same exit codes. The README describes how people use it today.
