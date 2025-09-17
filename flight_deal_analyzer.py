import json
from datetime import date
import statistics

# --- Data Simulation ---

def get_baseline_prices():
    """
    Returns a dictionary of typical baseline price ranges for various routes.
    In a real application, this would be determined dynamically from historical data.
    """
    return {
        "SFO-JFK": [380, 550],  # SF to New York
        "SFO-LAX": [120, 200],  # SF to Los Angeles
        "OAK-BCN": [850, 1200], # Oakland to Barcelona
        "SJC-HNL": [450, 650],  # San Jose to Honolulu
        "SFO-LHR": [900, 1300], # SF to London
        "SFO-CDG": [950, 1400], # SF to Paris
        "SJC-CUN": [400, 600],  # San Jose to Cancun
        "OAK-TPE": [900, 1300], # Oakland to Taipei
    }

def simulate_fetch_raw_deals():
    """
    Returns a list of raw flight deal data for testing purposes.
    This simulates finding deals on various platforms.
    """
    return [
        {
            "origin": "SFO", "destination_city": "Paris", "destination_airport": "CDG",
            "price_roundtrip_usd": 435, "airline": "TAP Air Portugal", "cabin": "Economy",
            "travel_window": "Jan-Mar 2026", "example_date_pair": ["2026-02-05", "2026-02-12"],
            "layovers": "1 stop (LIS)", "bags_included": "1 carry-on", "change_policy": "Fee applies",
            "book_with": [{"label": "Google Flights", "url": "..."}],
            "sources": [{"name": "Google Flights", "note": "price check"}],
            "notes_and_caveats": ["Long layover in Lisbon."]
        },
        {
            "origin": "OAK", "destination_city": "Taipei", "destination_airport": "TPE",
            "price_roundtrip_usd": 580, "airline": "Starlux", "cabin": "Economy",
            "travel_window": "Oct-Dec 2025", "example_date_pair": ["2025-11-10", "2025-11-20"],
            "layovers": "Nonstop", "bags_included": "2 checked bags", "change_policy": "No fee",
            "book_with": [{"label": "Airline", "url": "..."}],
            "sources": [{"name": "Starlux", "note": "fare rules"}],
            "notes_and_caveats": []
        },
        {
            "origin": "SJC", "destination_city": "Honolulu", "destination_airport": "HNL",
            "price_roundtrip_usd": 249, "airline": "Southwest", "cabin": "Economy",
            "travel_window": "Sep-Nov 2025 (weekends!)", "example_date_pair": ["2025-10-17", "2025-10-20"],
            "layovers": "Nonstop", "bags_included": "2 checked bags", "change_policy": "No fee",
            "book_with": [{"label": "Airline", "url": "..."}],
            "sources": [{"name": "Southwest", "note": "promo page"}],
            "notes_and_caveats": ["Southwest doesn't use assigned seats."]
        },
        {
            "origin": "SFO", "destination_city": "New York", "destination_airport": "JFK",
            "price_roundtrip_usd": 350, "airline": "Delta", "cabin": "Economy",
            "travel_window": "Oct 2025", "example_date_pair": ["2025-10-15", "2025-10-22"],
            "layovers": "Nonstop", "bags_included": "1 carry-on", "change_policy": "No fee",
            "book_with": [{"label": "Airline", "url": "..."}],
            "sources": [{"name": "Google Flights", "note": "price check"}],
            "notes_and_caveats": ["Not a significant discount."]
        },
        {
            "origin": "LAX", "destination_city": "Tokyo", "destination_airport": "HND",
            "price_roundtrip_usd": 500, "airline": "ZIPAIR", "cabin": "Economy",
            "travel_window": "Nov 2025", "example_date_pair": ["2025-11-05", "2025-11-12"],
            "layovers": "Nonstop", "bags_included": "1 carry-on", "change_policy": "Fee applies",
            "book_with": [{"label": "Airline", "url": "..."}],
            "sources": [{"name": "Google Flights", "note": "price check"}],
            "notes_and_caveats": ["Outside of Bay Area scope."]
        },
        {
            "origin": "SFO", "destination_city": "Los Angeles", "destination_airport": "LAX",
            "price_roundtrip_usd": 99, "airline": "Spirit", "cabin": "Basic Economy",
            "travel_window": "Oct-Nov 2025", "example_date_pair": ["2025-11-01", "2025-11-04"],
            "layovers": "Nonstop", "bags_included": "No carry-on", "change_policy": "Fee applies",
            "book_with": [{"label": "Google Flights", "url": "..."}],
            "sources": [{"name": "Google Flights", "note": "price check"}],
            "notes_and_caveats": ["Ultra-restrictive fare."]
        }
    ]

# --- Scoring Logic ---

def calculate_deal_score(deal, baseline_range, discount_pct):
    """Calculates the deal score based on a set of weighted criteria."""
    score = 0

    # 1. Price vs Baseline (40 points)
    if discount_pct >= 0.60: score += 40
    elif discount_pct >= 0.50: score += 35
    elif discount_pct >= 0.40: score += 30
    elif discount_pct >= 0.30: score += 25
    elif discount_pct >= 0.20: score += 15

    # 2. Good Dates (15 points)
    # Heuristic: broader windows and weekend mentions are better.
    if "year" in deal["travel_window"] or "months" in deal["travel_window"] or len(deal["travel_window"]) > 15:
        score += 15
    elif "weekend" in deal["travel_window"]:
        score += 12
    else:
        score += 8

    # 3. Routing Quality (15 points)
    if "Nonstop" in deal["layovers"]: score += 15
    elif "1 stop" in deal["layovers"]: score += 8
    else: score += 2

    # 4. Airline Quality (10 points) - simplified tier list
    quality_airlines = ["Starlux", "Southwest", "Delta", "United", "Alaska"]
    mid_tier_airlines = ["TAP Air Portugal", "JetBlue"]
    if deal["airline"] in quality_airlines: score += 10
    elif deal["airline"] in mid_tier_airlines: score += 6
    else: score += 2 # for low-cost carriers like Spirit

    # 5. Bag/Seating Policy (10 points)
    if "2 checked" in deal["bags_included"]: score += 10
    elif "1 checked" in deal["bags_included"]: score += 8
    elif "1 carry-on" in deal["bags_included"]: score += 6
    else: score += 1 # Basic economy with no carry-on

    # 6. Refund/Change Policy (10 points)
    if "No fee" in deal["change_policy"]: score += 10
    elif "Fee applies" in deal["change_policy"]: score += 5
    else: score += 0

    return min(score, 100) # Cap score at 100

# --- Output Formatting ---

def format_json_output(deal):
    """Formats the processed deal into the required JSON structure."""
    # Ensure all required keys are present
    json_deal = {
      "origin": deal.get("origin"),
      "destination_city": deal.get("destination_city"),
      "destination_airport": deal.get("destination_airport"),
      "price_roundtrip_usd": deal.get("price_roundtrip_usd"),
      "airline": deal.get("airline"),
      "cabin": deal.get("cabin"),
      "travel_window": deal.get("travel_window"),
      "example_date_pair": deal.get("example_date_pair"),
      "layovers": deal.get("layovers"),
      "bags_included": deal.get("bags_included"),
      "change_policy": deal.get("change_policy"),
      "deal_score": deal.get("deal_score"),
      "baseline_range_usd": deal.get("baseline_range_usd"),
      "discount_pct_vs_baseline": deal.get("discount_pct_vs_baseline"),
      "why_it’s_good": deal.get("why_it’s_good"),
      "book_with": deal.get("book_with", []),
      "sources": deal.get("sources", []),
      "notes_and_caveats": deal.get("notes_and_caveats", [])
    }
    return json.dumps(json_deal, indent=2)

def format_human_card_output(deal):
    """Formats the processed deal into the required human-readable card."""
    header = (f"[{deal['origin']} → {deal['destination_airport']}] "
              f"${deal['price_roundtrip_usd']} RT, {deal['layovers']}, "
              f"{deal['travel_window']}")

    # Build bullet points for why it's a good deal
    good_bullets = [f"* {deal['why_it’s_good']}"]
    if "weekend" in deal["travel_window"].lower():
        good_bullets.append("* Weekend travel is available.")
    if "checked bag" in deal["bags_included"]:
        good_bullets.append("* Checked bags included.")

    # Build booking links
    book_links = ["Book here:"]
    for link in deal.get("book_with", []):
        book_links.append(f"- {link['label']}: {link['url']}")

    # Build caveats
    caveats = ""
    if deal.get("notes_and_caveats"):
        caveats = "Caveats: " + " ".join(deal["notes_and_caveats"])

    card_parts = [
        header,
        "\n".join(good_bullets),
        "\n".join(book_links),
        caveats
    ]
    return "\n\n".join(filter(None, card_parts))


# --- Main Application Logic ---

def analyze_deals():
    """
    Main function to run the flight deal analysis.
    """
    print("Scanning for Bay Area flight deals...")

    raw_deals = simulate_fetch_raw_deals()
    baselines = get_baseline_prices()

    processed_deals = []

    for deal in raw_deals:
        if deal["origin"] not in ["SFO", "OAK", "SJC"]:
            continue

        route_key = f"{deal['origin']}-{deal['destination_airport']}"
        if route_key not in baselines:
            continue

        baseline_range = baselines[route_key]
        baseline_median = statistics.median(baseline_range)
        price = deal["price_roundtrip_usd"]

        if baseline_median == 0: continue
        discount_pct = (baseline_median - price) / baseline_median

        is_domestic = deal["destination_airport"] in ["JFK", "LAX", "HNL", "CUN"]
        min_discount = 0.30 if is_domestic else 0.35
        if discount_pct < min_discount:
            continue

        deal_score = calculate_deal_score(deal, baseline_range, discount_pct)

        full_deal = deal.copy()
        full_deal.update({
            "deal_score": deal_score,
            "baseline_range_usd": baseline_range,
            "discount_pct_vs_baseline": round(discount_pct, 2),
            "why_it’s_good": f"{round(discount_pct*100)}% off typical prices"
        })
        processed_deals.append(full_deal)

    qualifying_deals = [d for d in processed_deals if d["deal_score"] >= 70]
    qualifying_deals.sort(key=lambda x: x["deal_score"], reverse=True)

    print("\n" + "="*50 + "\n")
    if not qualifying_deals:
        print("No qualifying deals found today with a score of 70 or higher.")
    else:
        print(f"Found {len(qualifying_deals)} qualifying deals:\n")
        for i, deal in enumerate(qualifying_deals[:10]):
            print(f"--- DEAL #{i+1} | SCORE: {deal['deal_score']} ---")
            print(format_human_card_output(deal))
            print("\n--- JSON FOR THIS DEAL ---")
            print(format_json_output(deal))
            print("\n" + "="*50 + "\n")

    print("Flight deal analysis complete.")


if __name__ == "__main__":
    analyze_deals()
