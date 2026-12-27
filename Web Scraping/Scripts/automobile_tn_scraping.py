import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
import time
import re
from pathlib import Path

BASE_URL = "https://www.automobile.tn"
START_URL = BASE_URL + "/fr/occasion/1"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
}

cars = []
seen_urls = set()

def clean(text):
    return re.sub(r"\s+", " ", text).strip() if text else ""

def get_spec(card, css):
    element = card.select_one(css)
    return clean(element.get_text(" ", strip=True)) if element else None

# Scrape multiple pages
for page in range(1, 250):

    url = f"{BASE_URL}/fr/occasion/{page}"

    print(f"\nScraping page {page}: {url}")

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        cards = soup.select(".occasion-item-v2")

        if not cards:
            print("No more car listings found.")
            break

        for card in cards:

            link = card.select_one("a.occasion-link-overlay")

            if not link:
                continue

            car_url = urljoin(BASE_URL, link.get("href", "")) # type: ignore

            if car_url in seen_urls:
                continue

            seen_urls.add(car_url)

            title = get_spec(card, "h2")

            price = get_spec(card, ".price")

            image = card.select_one("img.thumb")
            image_url = image.get("src") if image else None

            description = get_spec(card, ".description p")

            location = get_spec(card, ".description span")

            car = {
                "Brand_Model": title,
                "Price": price,
                "Mileage": get_spec(card, "li.road"),
                "Year": get_spec(card, "li.year"),
                "Gearbox": get_spec(card, "li.boite"),
                "Transmission": get_spec(card, "li.transmission"),
                "Horsepower": get_spec(card, "li.horsepower"),
                "Fuel": get_spec(card, "li.fuel"),
                "Location": location,
                "Description": description,
                "Image_URL": image_url,
                "Listing_URL": car_url,
                "Scraped_At": datetime.now().isoformat()
            }

            cars.append(car)

        print(f"Found {len(cards)} cards | Total unique: {len(cars)}")

        time.sleep(2)

    except requests.RequestException as e:
        print(f"Error on page {page}: {e}")
        break

# Export results
df = pd.DataFrame(cars)

if not df.empty:
    data_dir = Path(__file__).resolve().parents[1] / "Data"
    data_dir.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        data_dir / "automobile_tn_cars.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\nScraping completed!")
    print(f"Total cars collected: {len(df)}")
else:
    print("No car listings collected.")
