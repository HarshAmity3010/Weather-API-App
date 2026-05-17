# Weather API App

A simple Python weather forecast application with a GUI.

## Features

- Search weather by city name
- View 5-day forecast with 3-hour intervals
- Built with tkinter and OpenWeather API

## Setup

1. Clone the repo
2. Install dependencies:
   ```bash
   conda install requests python-dotenv
   ```
3. Copy `.env.example` to `.env` in the project root and add your key:
   ```
   OPENWEATHER_API_KEY=your_actual_api_key_here
   ```
4. Get your free API key from [OpenWeatherMap](https://openweathermap.org/api)

## Usage

```bash
python weather.py
```

Enter a city name and view the 5-day forecast!

## Requirements

- Python 3.x
- requests library
- python-dotenv library
- OpenWeather API key (free tier available)

## Important

- `.env` file is excluded from Git (see `.gitignore`)
- Never commit API keys to version control
- The app loads the API key from `.env` automatically

## Environment Example

See [.env.example](.env.example) for the required variable names.
