# streamlit_travel_app.py
import streamlit as st
import pandas as pd
import json
from datetime import datetime, timedelta
from dateutil.parser import parse as parse_date
import uuid

# Optional mapping libs
try:
    import folium
    from streamlit_folium import st_folium
    FOLIUM_AVAILABLE = True
except Exception:
    FOLIUM_AVAILABLE = False

st.set_page_config(page_title="TravelBuddy — All-in-one travel planner", layout="wide")

# ---------------------------
# MOCK DATA & HELPERS
# ---------------------------

def generate_mock_flights(origin, destination, depart_date, return_date=None, n=5):
    """Return a DataFrame of mock flight options. Replace this with real API calls."""
    base_date = parse_date(depart_date)
    rows = []
    for i in range(n):
        depart_time = (base_date + pd.Timedelta(hours=6 + i * 3)).strftime("%Y-%m-%d %H:%M")
        duration_h = 3 + i  # hours
        arrival_time = (base_date + pd.Timedelta(hours=6 + i * 3 + duration_h)).strftime("%Y-%m-%d %H:%M")
        price = round(120 + i * 45 + (hash(origin+destination) % 50), 2)
        rows.append({
            "id": str(uuid.uuid4())[:8],
            "airline": ["SunAir","BlueJet","CloudFly","Orbit"][i % 4],
            "origin": origin,
            "destination": destination,
            "depart": depart_time,
            "arrive": arrival_time,
            "duration_h": duration_h,
            "stops": 0 if i % 3 != 0 else 1,
            "price_usd": price
        })
    return pd.DataFrame(rows)

def generate_mock_hotels(city, checkin, checkout, n=5):
    """Return a DataFrame of mock hotels. Replace with real Places/Booking APIs."""
    ci = parse_date(checkin)
    co = parse_date(checkout)
    nights = (co - ci).days or 1
    rows = []
    for i in range(n):
        name = f"{city} Hotel {chr(65+i)}"
        price = round(60 + i * 30 + (hash(city) % 40), 2)
        rating = round(3.5 + (i % 3) * 0.5, 1)
        lat = 37.7749 + (i * 0.01)  # mock coords; replace with real geocoding
        lon = -122.4194 + (i * 0.01)
        rows.append({
            "id": str(uuid.uuid4())[:8],
            "name": name,
            "city": city,
            "price_per_night": price,
            "total_price": round(price * nights, 2),
            "rating": rating,
            "lat": lat,
            "lon": lon,
            "nights": nights
        })
    return pd.DataFrame(rows)

# Itinerary stored in session_state
if "itinerary" not in st.session_state:
    st.session_state.itinerary = {"flights": [], "hotels": [], "notes": ""}

# ---------------------------
# UI: Header / Landing
# ---------------------------
def landing():
    st.markdown("""
    <div style="display:flex;align-items:center;gap:20px">
      <div style="flex:1">
        <h1 style="margin-bottom:6px">Trip planning made easy</h1>
        <p style="margin-top:0;color:#555">Plan, book, and explore with ease — all in one app.</p>
        <a href="#search" style="text-decoration:none">
          <button style="background:#ff6b4a;color:white;padding:12px 20px;border-radius:8px;border:none">Get Started</button>
        </a>
      </div>
      <div style="width:420px">
        <!-- image placeholder: replace with hero image path or CDN -->
        <img src="https://via.placeholder.com/420x260.png?text=Travel+App+Hero" style="width:100%;border-radius:8px" />
      </div>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------
# Search panels
# ---------------------------
def flight_search():
    st.header("Search Flights")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        origin = st.text_input("Origin (airport/city)", value="SFO")
    with col2:
        destination = st.text_input("Destination (airport/city)", value="LAX")
    with col3:
        depart_date = st.date_input("Depart date", value=datetime.today().date() + timedelta(days=14))
    with col4:
        return_date = st.date_input("Return date (optional)", value=(datetime.today().date() + timedelta(days=21)))
    st.write("Tip: this is a mock search. To use real flights, wire in a flights API and replace `generate_mock_flights`.")

    if st.button("Find Flights"):
        with st.spinner("Searching flights..."):
            df = generate_mock_flights(origin, destination, depart_date.strftime("%Y-%m-%d"))
            st.session_state.last_flight_results = df
            st.success(f"Found {len(df)} options")
            show_flight_results(df)

def show_flight_results(df):
    if df is None or df.empty:
        st.info("No flights found (mock).")
        return

    st.dataframe(df[["airline","origin","destination","depart","arrive","duration_h","stops","price_usd"]], use_container_width=True)
    # allow add to itinerary
    sel = st.selectbox("Select flight to add to itinerary (by id)", options=[""] + df["id"].tolist(), format_func=lambda x: x or " — none —")
    if sel:
        row = df[df["id"] == sel].iloc[0].to_dict()
        st.session_state.itinerary["flights"].append(row)
        st.success(f"Added flight {row['airline']} {row['id']} to itinerary")

def hotel_search():
    st.header("Search Hotels")
    col1, col2, col3 = st.columns(3)
    with col1:
        city = st.text_input("City", value="San Francisco")
    with col2:
        checkin = st.date_input("Check-in", value=datetime.today().date() + timedelta(days=14))
    with col3:
        checkout = st.date_input("Check-out", value=datetime.today().date() + timedelta(days=17))
    st.write("Tip: this is a mock search. Replace `generate_mock_hotels` with a real hotels/places API.")

    if st.button("Find Hotels"):
        with st.spinner("Searching hotels..."):
            df = generate_mock_hotels(city, checkin.strftime("%Y-%m-%d"), checkout.strftime("%Y-%m-%d"))
            st.session_state.last_hotel_results = df
            st.success(f"Found {len(df)} hotel options")
            show_hotel_results(df)

def show_hotel_results(df):
    if df is None or df.empty:
        st.info("No hotels found (mock).")
        return
    # show brief cards
    for _, r in df.iterrows():
        cols = st.columns([4,1])
        with cols[0]:
            st.markdown(f"**{r['name']}** — {r['rating']} ★  \nPrice / night: ${r['price_per_night']}  \nTotal: ${r['total_price']}")
        with cols[1]:
            if st.button(f"Add {r['name']}", key=f"addhotel_{r['id']}"):
                st.session_state.itinerary["hotels"].append(r.to_dict())
                st.success(f"Added {r['name']} to itinerary")

# ---------------------------
# Itinerary / Bookings
# ---------------------------
def itinerary_view():
    st.header("Your Itinerary")
    it = st.session_state.itinerary
    if not it["flights"] and not it["hotels"]:
        st.info("Your itinerary is empty. Add flights and hotels from the search results.")
        return

    if it["flights"]:
        st.subheader("Flights")
        for f in it["flights"]:
            st.markdown(f"- **{f['airline']}** {f['origin']} → {f['destination']} | {f['depart']} → {f['arrive']} · ${f['price_usd']}")

    if it["hotels"]:
        st.subheader("Hotels")
        for h in it["hotels"]:
            st.markdown(f"- **{h['name']}** ({h['nights']} nights) · ${h['total_price']} | Rating: {h['rating']}")

    st.text_area("Trip notes", value=it.get("notes",""), key="it_notes", on_change=lambda: save_notes())
    if st.button("Export Itinerary (JSON)"):
        export_itinerary_json(it)

    if st.button("Simulate Booking (mock)"):
        simulate_booking()

def save_notes():
    st.session_state.itinerary["notes"] = st.session_state.it_notes

def export_itinerary_json(it):
    fn = f"itinerary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    st.download_button("Download JSON", data=json.dumps(it, default=str, indent=2), file_name=fn, mime="application/json")

def simulate_booking():
    # This is a mock booking flow — in production you'd call booking APIs and handle confirmations/payments
    st.success("Processing bookings...")
    # create a fake confirmation
    conf = {
        "booking_id": str(uuid.uuid4()),
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "details": {
            "flights": len(st.session_state.itinerary["flights"]),
            "hotels": len(st.session_state.itinerary["hotels"])
        },
        "status": "CONFIRMED (mock)"
    }
    st.session_state.last_booking = conf
    st.success("Booking confirmed (mock) 🎉")
    st.json(conf)

# ---------------------------
# Map view
# ---------------------------
def map_view():
    st.header("Map: hotels & points")
    df = st.session_state.get("last_hotel_results")
    if df is None or df.empty:
        st.info("Search hotels to see them on the map (mock coords provided).")
        return
    if not FOLIUM_AVAILABLE:
        st.warning("Folium / streamlit-folium not available. Install them for maps.")
        st.dataframe(df[["name","lat","lon","price_per_night","rating"]])
        return

    # center map on first hotel
    m = folium.Map(location=[df.iloc[0]["lat"], df.iloc[0]["lon"]], zoom_start=12)
    for _, r in df.iterrows():
        popup_html = f"<b>{r['name']}</b><br/>${r['price_per_night']} per night<br/>Rating: {r['rating']}"
        folium.Marker(location=[r['lat'], r['lon']], popup=popup_html, tooltip=r["name"]).add_to(m)

    st_folium(m, width="100%", height=450)

# ---------------------------
# Footer: Metrics + integration notes
# ---------------------------
def footer():
    st.markdown("---")
    col1, col2 = st.columns([3,1])
    with col1:
        st.markdown("**Next steps & integration points**  \n• Replace mock functions with real APIs (flights, hotels, places).  \n• Add OAuth & payments for bookings (Stripe, Adyen).  \n• Persist itineraries to DB (Postgres/Firestore) and add user accounts.  \n• Add push notifications, itinerary sharing, and offline access.")
    with col2:
        st.markdown("**Metrics to track (MVP)**  \n• Conversion (search → booking)  \n• Retention (7/30 day)  \n• NPS / would-be-disappointed %  \n• Average bookings per user")

# ---------------------------
# App layout
# ---------------------------
def main():
    st.sidebar.title("TravelBuddy — MVP")
    nav = st.sidebar.radio("Go to", ["Home", "Search", "Itinerary", "Map", "Metrics / Notes"])
    if nav == "Home":
        landing()
    elif nav == "Search":
        st.markdown("### Search & Add to Itinerary")
        tab1, tab2 = st.tabs(["Flights", "Hotels"])
        with tab1:
            flight_search()
        with tab2:
            hotel_search()
    elif nav == "Itinerary":
        itinerary_view()
    elif nav == "Map":
        map_view()
    elif nav == "Metrics / Notes":
        st.header("MVP Metrics & Notes")
        st.write("Use this page to record early metrics and feedback.")
        st.text_area("Feedback / Notes", key="pm_notes")
        if st.button("Show session state (debug)"):
            st.json({k: str(v) for k,v in st.session_state.items()})

    footer()

if __name__ == "__main__":
    main()
