# Leavenworth rentals for Presidents' Day weekend 2027

**View the page: https://xanderfehsenfeld.github.io/leavenworth-presidents-day-2027/**

A searchable table of Airbnb rentals for two adults in and around Leavenworth, Washington, for Friday, February 12 to Monday, February 15, 2027. It is sorted by price, lowest first, and each row links to the listing on Airbnb with the dates filled in.

## What is on the page

- A search bar that searches every column
- Filters for length of stay, maximum price per night, distance from Leavenworth, property type and free cancellation
- Prices for the 3-night stay and both 2-night options
- A comparison with nearby weekends
- A note on whether to book now or wait

Prices are a snapshot from December 27, 2026 and will change. Check the listing on Airbnb for the current price.

## Updating the data

```sh
cd data
python3 ../scripts/scrape.py                 # Presidents' Day weekend
python3 ../scripts/scrape_other_weekends.py  # nearby weekends
cd ..
python3 scripts/build.py                     # writes data.js
```

`index.html` loads `data.js` directly, so there is no build step for the page itself.
