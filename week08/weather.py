import argparse
import os
import sys
from pathlib import Path

try:
    from week08.favorites import FavoritesManager
    from week08.weather_api import WeatherAPI, format_current_weather, format_forecast
except ImportError:
    from favorites import FavoritesManager
    from weather_api import WeatherAPI, format_current_weather, format_forecast

FAVORITES_FILE = Path(__file__).with_name("favorites.json")


def load_api_key():
    key = os.environ.get("WEATHER_API_KEY")
    if key:
        return key
    try:
        try:
            from week08 import config
        except ImportError:
            import config
    except ImportError:
        return None
    key = getattr(config, "WEATHER_API_KEY", None)
    if not key or key == "YOUR_API_KEY_HERE":
        return None
    return key


def build_parser():
    parser = argparse.ArgumentParser(description="Get weather from the command line.")
    commands = parser.add_subparsers(dest="command", required=True)

    current = commands.add_parser("current", help="Show current weather")
    current.add_argument("location", help="City name or favorite name")

    forecast = commands.add_parser("forecast", help="Show the forecast")
    forecast.add_argument("location", help="City name or favorite name")
    forecast.add_argument("--days", type=int, default=3, help="Number of days (1-3)")

    favorites = commands.add_parser("favorites", help="Manage favorite locations")
    fav_commands = favorites.add_subparsers(dest="favorites_command", required=True)

    add = fav_commands.add_parser("add", help="Add a favorite")
    add.add_argument("name")
    add.add_argument("location")

    fav_commands.add_parser("list", help="List favorites")

    remove = fav_commands.add_parser("remove", help="Remove a favorite")
    remove.add_argument("name")

    return parser


def run_favorites(args, manager):
    if args.favorites_command == "add":
        if manager.add(args.name, args.location):
            print(f"Added {args.name}: {args.location}")
            return 0
        print(f"Error: favorite '{args.name}' already exists.", file=sys.stderr)
        return 1

    if args.favorites_command == "remove":
        if manager.remove(args.name):
            print(f"Removed {args.name}")
            return 0
        print(f"Error: favorite '{args.name}' not found.", file=sys.stderr)
        return 1

    favorites = manager.list_all()
    if not favorites:
        print("No favorites saved.")
    for name, location in favorites.items():
        print(f"{name}: {location}")
    return 0


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    manager = FavoritesManager(FAVORITES_FILE)

    if args.command == "favorites":
        return run_favorites(args, manager)

    api_key = load_api_key()
    if not api_key:
        print(
            "Error: no API key found. Set WEATHER_API_KEY or create config.py.",
            file=sys.stderr,
        )
        return 1

    location = manager.get_location(args.location) or args.location
    client = WeatherAPI(api_key)

    if args.command == "current":
        data = client.get_current_weather(location)
        if data is None:
            print("Error: could not get current weather.", file=sys.stderr)
            return 1
        print(format_current_weather(data))
        return 0

    try:
        data = client.get_forecast(location, days=args.days)
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    if data is None:
        print("Error: could not get the forecast.", file=sys.stderr)
        return 1
    print(format_forecast(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())