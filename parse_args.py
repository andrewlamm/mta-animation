import argparse

def parse_args():
  parser = argparse.ArgumentParser(description='Run animation or save it to a GIF')

  parser.add_argument(
    "--force",
    action="store_true",
    help="Reload cache"
  )

  parser.add_argument(
    "--output",
    metavar="OUTPUT_FILE",
    help="Provide if you want to save animation as a GIF"
  )

  args = parser.parse_args()

  return args
