import pygame
from pygame.locals import *
import csv
from collections import defaultdict
import datetime
import pickle
import os
from colors import YELLOW, ROUTE_COLORS
from parse_args import parse_args
from PIL import Image
import cv2
import numpy as np

### MANHATTAN COORDINATES
COORD_TOP = 40.86658124197168
COORD_BOTTOM = 40.69809446922683
COORD_LEFT = -74.03600927838139
COORD_RIGHT = -73.81174369647842

MAP_FILENAME = 'maps/manhattan.png'

WIDTH = 1256 // 2
HEIGHT = 1320 // 2

# ### MIDTOWN MANHATTAN COORDINATES
# COORD_TOP = 40.783991516296204
# COORD_BOTTOM = 40.69846350741538
# COORD_LEFT = -74.02288751348478
# COORD_RIGHT = -73.93803604875484

# MAP_FILENAME = 'maps/midtown-manhattan.png'

# WIDTH = 994 // 2
# HEIGHT = 1328 // 2

# ### LOWER MANHATTAN COORDINATES
# COORD_TOP = 40.74316741416139
# COORD_BOTTOM = 40.69977101771482
# COORD_LEFT = -74.02454963961084
# COORD_RIGHT = -73.96791482511513

# MAP_FILENAME = 'maps/lower-manhattan.png'

# WIDTH = 1332 // 2
# HEIGHT = 1332 // 2

# ### NYC COORDINATES
# COORD_TOP = 40.913641235254175
# COORD_BOTTOM = 40.56592393393124
# COORD_LEFT = -74.12406232509545
# COORD_RIGHT = -73.73489063202942

# MAP_FILENAME = 'maps/nyc.png'

# WIDTH = 1134 // 2
# HEIGHT = 1342 // 2

COORD_WIDTH = COORD_RIGHT - COORD_LEFT
COORD_HEIGHT = COORD_TOP - COORD_BOTTOM

FPS = 300
VIDEO_FPS = 200

TRIPS_FILTER = ["Weekday"] # Only include trips on weekdays

START_TIME = '00:00:00'
END_TIME = '23:59:59'

DISTANCE_MULT = 85000
STATION_THRESHOLD = 2
CROSS_DAY_SUFFIX = "_CROSS_DAY"

# ICON_RADIUS = 10 # 10
# ROUTE_TEXT_SIZE = 14 # 12
# SHOW_ROUTE_TEXT = True
ICON_RADIUS = 8
ROUTE_TEXT_SIZE = 11
SHOW_ROUTE_TEXT = True

args = parse_args()

def hardcode_text(text, coord):
  if ICON_RADIUS == 12 and ROUTE_TEXT_SIZE == 16:
    if text in ["A"]:
      return coord
    if text in ["E", "Q"]:
      return (coord[0] - 1, coord[1] + 1)
    return (coord[0], coord[1] + 1)
  elif ICON_RADIUS == 10 and ROUTE_TEXT_SIZE == 14:
    if text in ["A"]:
      return coord
    if text in ["E"]:
      return (coord[0] - 1, coord[1] + 1)
    return (coord[0], coord[1] + 1)
  elif ICON_RADIUS == 8 and ROUTE_TEXT_SIZE == 11:
    return coord
  else:
    return coord


def calc_distance(coord1, coord2):
  return (((coord1[0] - coord2[0]) ** 2 + (coord1[1] - coord2[1]) ** 2) ** 0.5) * DISTANCE_MULT

def coord_to_pic(latitude, longitude):
  return ((longitude - COORD_LEFT) / COORD_WIDTH) * WIDTH, ((COORD_TOP - latitude) / COORD_HEIGHT) * HEIGHT

def parse_time(time, parse_day=False):
  hours = int(time[:time.index(':')])
  rest = time[time.index(':'):]
  days = hours // 24 if parse_day else 0
  hours %= 24
  return datetime.datetime.strptime(f'{str(hours)}{rest}', '%H:%M:%S') + datetime.timedelta(days=days)

def time_string(time):
  return time.strftime('%H:%M:%S')

def color_is_dark(color):
  color = color[1:7] if color[0] == "#" else color
  r = int(color[0:2], 16) # hex of R
  g = int(color[2:4], 16) # hex of G
  b = int(color[4:6], 16) # hex of B
  uicolors = [r / 255, g / 255, b / 255]
  c = [color / 12.92 if color <= 0.03928 else ((color + 0.055) / 1.055) ** 2.4 for color in uicolors]
  L = (0.2126 * c[0]) + (0.7152 * c[1]) + (0.0722 * c[2])
  return L <= 0.179

override_cache = args.force

print('Loading data...')
SEGMENTS = {}
if os.path.exists('cache/segments.pkl') and not override_cache:
  with open('cache/segments.pkl', 'rb') as file:
    SEGMENTS = pickle.load(file)
else:
  SEGMENTS_DICT = defaultdict(lambda: defaultdict(lambda: {}))
  with open('data/shapes.txt', 'r') as file:
    csv_reader = csv.reader(file)
    header = False
    for row in csv_reader:
      if not header:
        header = True
        continue

      shape_id = row[0]
      sequence = int(row[1])
      latitude = float(row[2])
      longitude = float(row[3])

      SEGMENTS_DICT[shape_id][sequence] = {'coord': (latitude, longitude), 'distance': None}
  for shape_id in SEGMENTS_DICT:
    SEGMENTS[shape_id] = list(map(lambda elm: elm[1], sorted(SEGMENTS_DICT[shape_id].items())))
    for i in range(len(SEGMENTS[shape_id])):
      if i == 0:
        SEGMENTS[shape_id][i]['distance'] = 0.0
      else:
        prev_coord = SEGMENTS[shape_id][i - 1]['coord']
        curr_coord = SEGMENTS[shape_id][i]['coord']
        segment_distance = calc_distance(prev_coord, curr_coord)
        SEGMENTS[shape_id][i]['distance'] = SEGMENTS[shape_id][i - 1]['distance'] + segment_distance

  with open('cache/segments.pkl', 'wb') as file:
    pickle.dump(SEGMENTS, file)

STOPS = {}
if os.path.exists('cache/stops.pkl') and not override_cache:
  with open('cache/stops.pkl', 'rb') as file:
    STOPS = pickle.load(file)
else:
  with open('data/stops.txt', 'r') as file:
    csv_reader = csv.reader(file)
    header = False
    for row in csv_reader:
      if not header:
        header = True
        continue

      stop_id = row[0]
      latitude = float(row[2])
      longitude = float(row[3])

      STOPS[stop_id] = (latitude, longitude)

  with open('cache/stops.pkl', 'wb') as file:
    pickle.dump(STOPS, file)

TRIPS = {}
if os.path.exists('cache/trips.pkl') and not override_cache:
  with open('cache/trips.pkl', 'rb') as file:
    TRIPS = pickle.load(file)
else:
  with open('data/trips.txt', 'r') as file:
    csv_reader = csv.reader(file)
    header = False
    for row in csv_reader:
      if not header:
        header = True
        continue

      trip_id = row[1]
      route_id = row[0]
      service_id = row[2]
      shape_id = row[5]

      # if service_id in TRIPS_FILTER:
      #   TRIPS[trip_id] = (route_id, shape_id)
      TRIPS[trip_id] = (route_id, shape_id, service_id)

  with open('cache/trips.pkl', 'wb') as file:
    pickle.dump(TRIPS, file)

STOP_TIMES = {}
if os.path.exists('cache/stop_times.pkl') and not override_cache:
  with open('cache/stop_times.pkl', 'rb') as file:
    STOP_TIMES = pickle.load(file)
else:
  STOP_TIMES_DICT = defaultdict(lambda: defaultdict(lambda: {}))
  with open('data/stop_times.txt', 'r') as file:
    csv_reader = csv.reader(file)
    header = False
    for row in csv_reader:
      if not header:
        header = True
        continue

      trip_id = row[0]
      arrival_time = parse_time(row[2], parse_day=True)
      departure_time = parse_time(row[3], parse_day=True)
      if arrival_time == departure_time:
        departure_time = departure_time + datetime.timedelta(seconds=1)
      stop_id = row[1]
      sequence = int(row[4])

      STOP_TIMES_DICT[trip_id][sequence] = {'arrival_time': arrival_time,
                                            'departure_time': departure_time,
                                            'stop_id': stop_id,
                                            'distance': None}
  WARNING_CACHE = set()

  STOP_TIMES = {}
  for trip_id in STOP_TIMES_DICT:
    STOP_TIMES[trip_id] = list(map(lambda elm: elm[1], sorted(STOP_TIMES_DICT[trip_id].items())))

    cross_day = False
    for i in range(len(STOP_TIMES[trip_id])):
      if STOP_TIMES[trip_id][i]["arrival_time"].day > 1:
        cross_day = True
        break

    shape_id = TRIPS[trip_id][1]

    current_sequence_num = 0
    for i in range(len(STOP_TIMES[trip_id])):
      if i == 0:
        STOP_TIMES[trip_id][i]['distance'] = 0.0
      else:
        latitude, longitude = STOPS[STOP_TIMES[trip_id][i]['stop_id']]
        new_sequence_num = current_sequence_num

        while new_sequence_num < len(SEGMENTS[shape_id]) and calc_distance(SEGMENTS[shape_id][new_sequence_num]['coord'], (latitude, longitude)) > STATION_THRESHOLD:
          new_sequence_num += 1

        if new_sequence_num >= len(SEGMENTS[shape_id]):
          # could not find stop in shape, find closest instead
          min_distance = float('inf')
          min_index = -1
          for j in range(current_sequence_num, len(SEGMENTS[shape_id])):
            distance = calc_distance(SEGMENTS[shape_id][j]['coord'], (latitude, longitude))
            if distance < min_distance:
              min_distance = distance
              min_index = j
          new_sequence_num = min_index

          # Only print warning if new
          if (trip_id, shape_id, STOP_TIMES[trip_id][i]['stop_id']) not in WARNING_CACHE:
            WARNING_CACHE.add((trip_id, shape_id, STOP_TIMES[trip_id][i]['stop_id']))
            print(f'Warning: Could not find stop {STOP_TIMES[trip_id][i]["stop_id"]} in shape {shape_id}, using closest point instead at distance {min_distance:.2f} coordinate {SEGMENTS[shape_id][new_sequence_num]["coord"]}')

        STOP_TIMES[trip_id][i]['distance'] = (SEGMENTS[shape_id][new_sequence_num]['distance'] - SEGMENTS[shape_id][current_sequence_num]['distance']) + STOP_TIMES[trip_id][i - 1]['distance']
        current_sequence_num = new_sequence_num

    if cross_day:
      # Duplicate this trip with OG times and then also shift original trip back by 1 day
      STOP_TIMES[f"{trip_id}{CROSS_DAY_SUFFIX}"] = [stop.copy() for stop in STOP_TIMES[trip_id]]

      for i in range(len(STOP_TIMES[trip_id])):
        STOP_TIMES[trip_id][i]["arrival_time"] = STOP_TIMES[trip_id][i]["arrival_time"] - datetime.timedelta(days=1)
        STOP_TIMES[trip_id][i]["departure_time"] = STOP_TIMES[trip_id][i]["departure_time"] - datetime.timedelta(days=1)

  with open('cache/stop_times.pkl', 'wb') as file:
    pickle.dump(STOP_TIMES, file)

trips_with_cross_day = [trip_id for trip_id in TRIPS if f"{trip_id}{CROSS_DAY_SUFFIX}" in STOP_TIMES]
for trip_id in trips_with_cross_day:
  TRIPS[f"{trip_id}{CROSS_DAY_SUFFIX}"] = TRIPS[trip_id]

TRIP_DATA = {}
for trip_id in TRIPS:
  if TRIPS[trip_id][2] in TRIPS_FILTER:
    TRIP_DATA[trip_id] = {'active': False,
                          'at_stop': False,
                          'distance_delta': 0.0,
                          'total_shape_length': 0.0,
                          'current_shape_index': 0, # index of the shape coord we are going to
                          'current_stop_index': 0, # index of the stop we are going to
                          'coord': None}

def update_trips():
  for trip_id in TRIP_DATA:
    if not TRIP_DATA[trip_id]['active']:
      if STOP_TIMES[trip_id][0]['arrival_time'] == curr_time:
        TRIP_DATA[trip_id]['active'] = True
        TRIP_DATA[trip_id]['at_stop'] = True
        TRIP_DATA[trip_id]['coord'] = STOPS[STOP_TIMES[trip_id][0]['stop_id']]
    else:
      if STOP_TIMES[trip_id][TRIP_DATA[trip_id]['current_stop_index']]['arrival_time'] == curr_time:
        # logic for arriving at stop
        TRIP_DATA[trip_id]['total_shape_length'] += TRIP_DATA[trip_id]['distance_delta']

        TRIP_DATA[trip_id]['at_stop'] = True
        # TRIP_DATA[trip_id]['coord'] = STOPS[STOP_TIMES[trip_id][TRIP_DATA[trip_id]['current_stop_index']]['stop_id']]
      elif TRIP_DATA[trip_id]['at_stop']:
        if STOP_TIMES[trip_id][TRIP_DATA[trip_id]['current_stop_index']]['departure_time'] == curr_time:
          # logic for departing stop
          TRIP_DATA[trip_id]['at_stop'] = False
          TRIP_DATA[trip_id]['current_stop_index'] += 1

          if TRIP_DATA[trip_id]['current_stop_index'] >= len(STOP_TIMES[trip_id]):
            TRIP_DATA[trip_id]['active'] = False
          else:
            current_stop = STOP_TIMES[trip_id][TRIP_DATA[trip_id]['current_stop_index']]
            prev_stop = STOP_TIMES[trip_id][TRIP_DATA[trip_id]['current_stop_index'] - 1]

            total_distance = current_stop['distance'] - TRIP_DATA[trip_id]['total_shape_length']
            total_time = (current_stop['arrival_time'] - prev_stop['departure_time']).seconds

            TRIP_DATA[trip_id]['distance_delta'] = total_distance / total_time
        else:
          # still at stop
          pass
      else:
        # logic for continuing on route
        TRIP_DATA[trip_id]['total_shape_length'] += TRIP_DATA[trip_id]['distance_delta']
        shape_id = TRIPS[trip_id][1]

        assert TRIP_DATA[trip_id]['current_shape_index'] + 1 <= len(SEGMENTS[shape_id])

        while TRIP_DATA[trip_id]['total_shape_length'] >= SEGMENTS[shape_id][TRIP_DATA[trip_id]['current_shape_index']]['distance']:
          TRIP_DATA[trip_id]['current_shape_index'] += 1
          assert TRIP_DATA[trip_id]['current_shape_index'] < len(SEGMENTS[shape_id]), f"Exceeded shape length for trip {trip_id} (shape ID {shape_id}) at time {curr_time}. Total shape length: {TRIP_DATA[trip_id]['total_shape_length']}, shape max distance: {SEGMENTS[shape_id][-1]['distance']}"

        shape_index = TRIP_DATA[trip_id]['current_shape_index']
        assert shape_index > 0, f"Shape index is 0 for trip {trip_id} at time {curr_time}" # make sure we can go back one segment

        segment_length = SEGMENTS[shape_id][shape_index]['distance'] - SEGMENTS[shape_id][shape_index - 1]['distance']
        current_segment_length = TRIP_DATA[trip_id]['total_shape_length'] - SEGMENTS[shape_id][shape_index - 1]['distance']
        ratio = current_segment_length / segment_length

        next_coord = SEGMENTS[shape_id][shape_index]['coord']
        prev_coord = SEGMENTS[shape_id][shape_index - 1]['coord']

        TRIP_DATA[trip_id]['coord'] = (prev_coord[0] + (next_coord[0] - prev_coord[0]) * ratio,
                                      prev_coord[1] + (next_coord[1] - prev_coord[1]) * ratio)

start_time = parse_time(START_TIME)
end_time = parse_time(END_TIME)
curr_time = start_time

print("Initializing trips...")
curr_time = start_time
for trip_id in TRIP_DATA:
  for i in range(len(STOP_TIMES[trip_id])):
    if STOP_TIMES[trip_id][0]['arrival_time'] <= curr_time and STOP_TIMES[trip_id][i]['arrival_time'] > curr_time:
      TRIP_DATA[trip_id]['active'] = True
      TRIP_DATA[trip_id]['current_stop_index'] = i

      shape_id = TRIPS[trip_id][1]

      stop_index = TRIP_DATA[trip_id]['current_stop_index']
      stop = STOP_TIMES[trip_id][stop_index]
      prev_stop = STOP_TIMES[trip_id][stop_index - 1]
      stop_distance = stop['distance'] - prev_stop['distance']
      stop_time = (stop['arrival_time'] - prev_stop['departure_time']).seconds

      TRIP_DATA[trip_id]['distance_delta'] = stop_distance / stop_time

      time_passed = 0
      if curr_time >= prev_stop['arrival_time'] and curr_time < prev_stop['departure_time']:
        time_passed = 0
        TRIP_DATA[trip_id]['at_stop'] = True
        TRIP_DATA[trip_id]['total_shape_length'] = prev_stop['distance']

        TRIP_DATA[trip_id]['current_stop_index'] -= 1
      else:
        time_passed = (curr_time - prev_stop['departure_time']).seconds
        TRIP_DATA[trip_id]['total_shape_length'] = prev_stop['distance'] + TRIP_DATA[trip_id]['distance_delta'] * time_passed

      for j in range(len(SEGMENTS[shape_id])):
        if SEGMENTS[TRIPS[trip_id][1]][j]['distance'] >= TRIP_DATA[trip_id]['total_shape_length']:
          TRIP_DATA[trip_id]['current_shape_index'] = j
          break

      shape_index = TRIP_DATA[trip_id]['current_shape_index']
      segment_length = SEGMENTS[shape_id][shape_index]['distance'] - SEGMENTS[shape_id][shape_index - 1]['distance']
      current_segment_length = TRIP_DATA[trip_id]['total_shape_length'] - SEGMENTS[shape_id][shape_index - 1]['distance']
      ratio = current_segment_length / segment_length

      next_coord = SEGMENTS[shape_id][shape_index]['coord']
      prev_coord = SEGMENTS[shape_id][shape_index - 1]['coord']

      TRIP_DATA[trip_id]['coord'] = (prev_coord[0] + (next_coord[0] - prev_coord[0]) * ratio,
                                    prev_coord[1] + (next_coord[1] - prev_coord[1]) * ratio)

      break

  # Special case if starting time is at the end of the trip
  if STOP_TIMES[trip_id][-1]['arrival_time'] <= curr_time and STOP_TIMES[trip_id][-1]['departure_time'] > curr_time:
    TRIP_DATA[trip_id]['active'] = True
    TRIP_DATA[trip_id]['at_stop'] = True
    TRIP_DATA[trip_id]['current_stop_index'] = len(STOP_TIMES[trip_id]) - 1
    TRIP_DATA[trip_id]['total_shape_length'] = STOP_TIMES[trip_id][-1]['distance']
    TRIP_DATA[trip_id]['current_shape_index'] = len(SEGMENTS[TRIPS[trip_id][1]]) - 1
    shape_id = TRIPS[trip_id][1]
    shape_index = TRIP_DATA[trip_id]['current_shape_index']
    TRIP_DATA[trip_id]['coord'] = SEGMENTS[shape_id][shape_index]['coord']



print("Starting animation...")
pygame.init()
pygame.display.set_caption('MTA Animation')

screen = pygame.display.set_mode((WIDTH, HEIGHT))
img = pygame.image.load(MAP_FILENAME).convert()
img = pygame.transform.scale(img, (WIDTH, HEIGHT))
screen.blit(img, (0, 0))

# Prints segments (with random colors) for debugging
# import random
# for shape_id in SEGMENTS:
#   color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
#   for i in range(1, len(SEGMENTS[shape_id])):
#     pygame.draw.line(screen, color,
#       coord_to_pic(SEGMENTS[shape_id][i - 1]['coord'][0], SEGMENTS[shape_id][i - 1]['coord'][1]),
#       coord_to_pic(SEGMENTS[shape_id][i]['coord'][0], SEGMENTS[shape_id][i]['coord'][1]), 2)



bigfont = pygame.font.SysFont('Helvetica', 28, bold=True)
smallfont = pygame.font.SysFont('Helvetica', ROUTE_TEXT_SIZE, bold=True)

screenOn = True
started = False

video = None

if args.output is not None:
  fourcc = cv2.VideoWriter_fourcc(*'avc1')
  video = cv2.VideoWriter(args.output, fourcc, VIDEO_FPS, (WIDTH, HEIGHT))

while screenOn:
  pygame.time.Clock().tick(FPS)
  for event in pygame.event.get():
    if event.type == pygame.QUIT:
      screenOn = False
    elif event.type == pygame.MOUSEBUTTONUP or (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE):
      started = True

  if not started and args.output is not None:
    started = True

  screen.blit(img, (0, 0))
  text = bigfont.render(time_string(curr_time), True, (0, 0, 0))
  text_surface = pygame.Surface(text.get_size())
  text_surface.set_alpha(162)
  text_surface.fill((255, 255, 255))
  text_surface.blit(text, (0, 0))
  # screen.blit(bigfont.render(time_string(curr_time), True, (0, 0, 0)), (15, 15))
  screen.blit(text_surface, (15, 15))

  # draw trips
  for trip_id in TRIP_DATA:
    if TRIP_DATA[trip_id]['active']:
      coord = coord_to_pic(TRIP_DATA[trip_id]['coord'][0], TRIP_DATA[trip_id]['coord'][1])
      coord = (int(coord[0]), int(coord[1]))
      route_id = TRIPS[trip_id][0]

      route_text = route_id
      if route_id == "H" or route_id == "FS" or route_id == "GS":
        route_text = "S"
      elif route_id[-1] == "X":
        route_text = route_id[:-1]

      color = ROUTE_COLORS[route_id]


      if route_id[-1] == "X":
        pygame.draw.polygon(screen, color, [(coord[0] - ICON_RADIUS, coord[1]), (coord[0], coord[1] + ICON_RADIUS), (coord[0] + ICON_RADIUS, coord[1]), (coord[0], coord[1] - ICON_RADIUS)], 0)
      else:
        pygame.draw.circle(screen, color, coord, ICON_RADIUS)

      if SHOW_ROUTE_TEXT:
        # textcolor = (255, 255, 255) if color_is_dark(color) else (0, 0, 0)
        textcolor = (0, 0, 0) if color == YELLOW else (255, 255, 255)
        text = smallfont.render(route_text, True, textcolor)
        screen.blit(text, text.get_rect(center=hardcode_text(route_text, coord)))

  pygame.display.flip()

  if args.output is not None:
    raw_string = pygame.image.tostring(screen, 'RGB')
    image = Image.frombytes("RGB", (WIDTH, HEIGHT), raw_string)
    video.write(cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR))

  if curr_time < end_time and started:
    curr_time += datetime.timedelta(seconds=1)
    update_trips()
  elif curr_time >= end_time and args.output is not None:
    print("Finished animation and saving video...")
    pygame.quit()
    screenOn = False

if video is not None:
  print(f'Saving video to {args.output}...')
  video.release()
  print("Saved video successfully! Quitting program...")
