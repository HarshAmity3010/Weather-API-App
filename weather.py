import os
import datetime as dt
from collections import Counter, defaultdict
import tkinter as tk
from tkinter import ttk, messagebox

import requests

# Try to load from .env, if available
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

API_KEY = os.getenv("OPENWEATHER_API_KEY")
GEOCODE_URL = "https://api.openweathermap.org/geo/1.0/direct"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def require_api_key():
    if not API_KEY:
        raise ValueError(
            "Missing OPENWEATHER_API_KEY. Create a .env file or set the environment variable before running the app."
        )


def fetch_coordinates(city):
    require_api_key()
    if not city.strip():
        raise ValueError("Please enter a city name.")

    params = {"q": city.strip(), "limit": 1, "appid": API_KEY}
    resp = requests.get(GEOCODE_URL, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if not data:
        raise ValueError("City not found. Try another city name.")

    loc = data[0]
    parts = [loc.get("name", city)]
    if loc.get("state"):
        parts.append(loc["state"])
    if loc.get("country"):
        parts.append(loc["country"])
    place = ", ".join(parts)

    return place, loc["lat"], loc["lon"]


def fetch_5day_3hour_forecast(lat, lon):
    require_api_key()
    params = {
        "lat": lat,
        "lon": lon,
        "appid": API_KEY,
        "units": "metric",
    }
    resp = requests.get(FORECAST_URL, params=params, timeout=20)

    if resp.status_code in (401, 403):
        raise PermissionError("API key is invalid or access is denied.")

    resp.raise_for_status()
    data = resp.json()

    if "list" not in data or not data["list"]:
        raise ValueError(data.get("message", "No forecast data returned."))

    return data


def aggregate_daily(entries, timezone_offset_seconds):
    grouped = defaultdict(list)

    for item in entries:
        local_dt = dt.datetime.utcfromtimestamp(item["dt"] + timezone_offset_seconds)
        day_key = local_dt.strftime("%Y-%m-%d")
        grouped[day_key].append(item)

    daily_rows = []
    for day in sorted(grouped.keys()):
        points = grouped[day]
        temps = [
            p["main"]["temp"] for p in points if "main" in p and "temp" in p["main"]
        ]
        humidity = [
            p["main"]["humidity"]
            for p in points
            if "main" in p and "humidity" in p["main"]
        ]
        wind = [
            p["wind"]["speed"] for p in points if "wind" in p and "speed" in p["wind"]
        ]
        conditions = [p["weather"][0]["main"] for p in points if p.get("weather")]

        row = {
            "date": day,
            "condition": (
                Counter(conditions).most_common(1)[0][0] if conditions else "N/A"
            ),
            "min_c": round(min(temps), 1) if temps else "N/A",
            "max_c": round(max(temps), 1) if temps else "N/A",
            "avg_c": round(sum(temps) / len(temps), 1) if temps else "N/A",
            "humidity": round(sum(humidity) / len(humidity), 0) if humidity else "N/A",
            "wind": round(sum(wind) / len(wind), 1) if wind else "N/A",
        }
        daily_rows.append(row)

    return daily_rows


def clear_table():
    for item in tree.get_children():
        tree.delete(item)


def update_weather(event=None):
    city = city_var.get()
    status_var.set("Loading free-tier forecast (5-day, 3-hour)...")
    root.update_idletasks()
    clear_table()

    try:
        place, lat, lon = fetch_coordinates(city)
        payload = fetch_5day_3hour_forecast(lat, lon)

        timezone_offset = payload.get("city", {}).get("timezone", 0)
        entries = payload.get("list", [])
        daily = aggregate_daily(entries, timezone_offset)

        if not daily:
            raise ValueError("No daily summary could be generated.")

        # Summary card from first 3-hour point (nearest forecast)
        first = entries[0]
        first_cond = first.get("weather", [{}])[0].get("main", "N/A")
        first_temp = first.get("main", {}).get("temp", "N/A")
        first_hum = first.get("main", {}).get("humidity", "N/A")
        first_pres = first.get("main", {}).get("pressure", "N/A")
        first_wind = first.get("wind", {}).get("speed", "N/A")

        title_var.set(place)
        summary_var.set(f"{first_cond} | {first_temp} C")
        detail_var.set(
            f"Humidity: {first_hum}%   Pressure: {first_pres} hPa   Wind: {first_wind} m/s"
        )

        for idx, day in enumerate(daily, start=1):
            tree.insert(
                "",
                "end",
                values=(
                    idx,
                    day["date"],
                    day["condition"],
                    day["min_c"],
                    day["max_c"],
                    day["avg_c"],
                    day["humidity"],
                    day["wind"],
                ),
            )

        status_var.set("Loaded: 5-day daily summary (from 3-hour forecast).")

    except PermissionError as e:
        messagebox.showerror("Access Error", str(e))
        status_var.set("Access denied.")
    except requests.RequestException as e:
        messagebox.showerror("Network Error", f"Failed to fetch data: {e}")
        status_var.set("Network error.")
    except ValueError as e:
        messagebox.showwarning("Input/Data Error", str(e))
        status_var.set("Input/data error.")
    except Exception as e:
        messagebox.showerror("Unexpected Error", f"Something went wrong: {e}")
        status_var.set("Unexpected error.")


# UI
root = tk.Tk()
root.title("Weather Forecast Dashboard")
root.geometry("1050x700")
root.minsize(920, 600)
root.configure(bg="#edf2f7")

style = ttk.Style()
style.theme_use("clam")

style.configure("Main.TFrame", background="#edf2f7")
style.configure("Card.TFrame", background="#ffffff")
style.configure(
    "Header.TLabel",
    background="#edf2f7",
    foreground="#1f2937",
    font=("Segoe UI", 24, "bold"),
)
style.configure(
    "SubHeader.TLabel",
    background="#ffffff",
    foreground="#111827",
    font=("Segoe UI", 18, "bold"),
)
style.configure(
    "Body.TLabel", background="#ffffff", foreground="#374151", font=("Segoe UI", 11)
)
style.configure(
    "Status.TLabel", background="#edf2f7", foreground="#4b5563", font=("Segoe UI", 10)
)
style.configure("Search.TButton", font=("Segoe UI", 11, "bold"), padding=8)
style.configure("Treeview.Heading", font=("Segoe UI Semibold", 10))
style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))

main = ttk.Frame(root, style="Main.TFrame", padding=(20, 16))
main.pack(fill="both", expand=True)

ttk.Label(main, text="Forecast Weather Data", style="Header.TLabel").pack(
    anchor="w", pady=(0, 10)
)

search_card = ttk.Frame(main, style="Card.TFrame", padding=(16, 16))
search_card.pack(fill="x", pady=(0, 12))

city_var = tk.StringVar()
entry = ttk.Entry(search_card, textvariable=city_var, font=("Segoe UI", 12), width=40)
entry.pack(side="left", padx=(0, 10), ipady=4)
entry.bind("<Return>", update_weather)

ttk.Button(
    search_card, text="Get Forecast", style="Search.TButton", command=update_weather
).pack(side="left")

summary_card = ttk.Frame(main, style="Card.TFrame", padding=(16, 14))
summary_card.pack(fill="x", pady=(0, 12))

title_var = tk.StringVar(value="Enter a city to begin")
summary_var = tk.StringVar(
    value="Nearest forecast condition and temperature will appear here"
)
detail_var = tk.StringVar(value="Humidity, pressure, and wind will appear here")

ttk.Label(summary_card, textvariable=title_var, style="SubHeader.TLabel").pack(
    anchor="w"
)
ttk.Label(summary_card, textvariable=summary_var, style="Body.TLabel").pack(
    anchor="w", pady=(4, 2)
)
ttk.Label(summary_card, textvariable=detail_var, style="Body.TLabel").pack(anchor="w")

table_card = ttk.Frame(main, style="Card.TFrame", padding=(8, 8))
table_card.pack(fill="both", expand=True)

columns = ("day_no", "date", "condition", "min_c", "max_c", "avg_c", "humidity", "wind")
tree = ttk.Treeview(table_card, columns=columns, show="headings")

tree.heading("day_no", text="#")
tree.heading("date", text="Date")
tree.heading("condition", text="Condition")
tree.heading("min_c", text="Min C")
tree.heading("max_c", text="Max C")
tree.heading("avg_c", text="Avg C")
tree.heading("humidity", text="Humidity %")
tree.heading("wind", text="Wind m/s")

tree.column("day_no", width=50, anchor="center")
tree.column("date", width=130, anchor="center")
tree.column("condition", width=140, anchor="center")
tree.column("min_c", width=90, anchor="center")
tree.column("max_c", width=90, anchor="center")
tree.column("avg_c", width=90, anchor="center")
tree.column("humidity", width=110, anchor="center")
tree.column("wind", width=100, anchor="center")

scroll = ttk.Scrollbar(table_card, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scroll.set)

tree.pack(side="left", fill="both", expand=True)
scroll.pack(side="right", fill="y")

status_var = tk.StringVar(value="Ready.")
ttk.Label(main, textvariable=status_var, style="Status.TLabel").pack(
    anchor="w", pady=(8, 0)
)

entry.focus()
root.mainloop()
