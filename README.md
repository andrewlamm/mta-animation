# Animation of MTA Subway routes

Run the python script `animation.py` to view animation of MTA subway routes. Click SPACE to start the animation, or provide the argument `--output FILENAME.mp4` to save the animation as a video file.

## Making own animation

You can create your own animations by modifying the `animation.py` script.    

### Using own map
Upload an image of the map and update the `MAP_FILENAME`, `COORD_TOP`, `COORD_BOTTOM`, `COORD_LEFT`, and `COORD_RIGHT` variables in the `animation.py` script. Then, update the `WIDTH` and `HEIGHT` variables to match the dimensions of your map image.

### Changing time of day
To change the start and end time of the animation, update the `START_TIME` and `END_TIME` variables. Note that crossday timestamps are currently not supported. The time should be in the format `HH:MM:SS`. You can also change the `TRIPS_FILTER` variable to filter for which trips to include, such as weekday trips or saturday/sunday trips.

### Changing FPS
Change the FPS variable to change speed of animation. Note that higher values can cause inconsistencies in the animation speed depending on the performance of your computer. As such, it is recommended to save an animation to a video, which ensures consistent playback speed. Update the `VIDEO_FPS` variable to change the framerate of the saved video.

### Font sizes
`ICON_RADIUS` determines the radius of the subway icons, `ROUTE_TEXT_SIZE` determines the font size of the route text, and `SHOW_ROUTE_TEXT` determines whether to show the route text in to the subway icons. Note that the centering of the route text is not always consistent, so the `hardcode_text` function may need to be updated to adjust the position of certain routes for different font sizes and icon sizes.

## Cached Files

The script stores the processed data into pickled files in the `cache` folder. This is to speed up the loading time of the animation. If you would like to update the data, you can delete the files in the `cache` folder or pass the `--force` flag when running the script.

## Updating route data

To update the GFTS data, replace the `calendar.txt`, `routes.txt`, `shapes.txt`, `stop_times.txt`, and `stops.txt` files in the `data` folder. You will then need to clear the cached files, either by deleting the files in the `cache` folder or passing the `--force` flag when running the `animation.py` script. 

## Generalizing the script to other transit systems

You should be able to use this script to animate other transit systems that provide GTFS data by replacing the files in the `data` folder and also updating the parsing code to use the right indices for the various files. Additionally, if the files provide a `direction` field, then you can use that instead of making the script calculate it.
