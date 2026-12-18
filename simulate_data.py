"""
Generates data_raw.csv: simulated Yandex Go ride orders, Almaty + Astana, October 2026.
Author: Adilet Sattar. Seed = 42, so anyone who runs this gets the same file.

Real anchors (see data_note.pdf for links):
- Average pickup in megacities ~3 min (Yandex Taxi head, Digital Business, 06.08.2026)
- A driver completes 2-5 trips per hour (same source)
- Avg Yandex Go trip 1,134 KZT, ~1,250 KZT at peak; 2-4 km ~720 KZT, 9-12 km ~1,517 KZT
  (Quest MRC study, Digital Business, 30.03.2026)
- Service outage 9-11 Oct 2026 (Kapital.kz, 13.10.2026; Azattyq Ruhy)
Everything else (hourly demand curve, driver supply curve, district split, the link between
supply/demand and waiting, cancellation rates, dirty-data errors) is my own assumption.
"""
import numpy as np, pandas as pd

rng = np.random.default_rng(42)
N = 6000

districts = {
    "Almaty": ["Almaly", "Auezov", "Bostandyk", "Medeu", "Zhetysu", "Turksib", "Nauryzbay", "Alatau"],
    "Astana": ["Yesil", "Almaty_dist", "Saryarka", "Baikonur", "Nura"],
}
# hourly demand weights (orders) for weekdays and weekends: peaks 07-10 and 17-20 on weekdays
wd = np.array([1.2,.7,.5,.4,.4,.7,1.8,4.2,5.6,4.6,3.0,2.8,3.0,2.9,2.8,3.0,3.6,5.2,5.9,5.0,3.6,3.0,2.4,1.8])
we = np.array([2.0,1.6,1.1,.7,.5,.5,.7,1.2,1.8,2.4,3.0,3.3,3.5,3.5,3.4,3.4,3.5,3.7,3.9,3.8,3.5,3.2,2.8,2.4])
# driver supply index by hour: grows slower than demand at peaks (drivers stuck in traffic, 2-5 trips/h)
supply = np.array([1.4,1.0,.8,.6,.6,.9,1.9,3.0,3.3,3.3,3.2,3.1,3.2,3.2,3.1,3.2,3.3,3.4,3.5,3.4,3.3,3.0,2.6,2.0])

days = pd.date_range("2026-10-01", "2026-10-31", freq="D")
rows = []
for i in range(N):
    day = days[rng.integers(len(days))]
    weekend = day.dayofweek >= 5
    w = we if weekend else wd
    hour = rng.choice(24, p=w / w.sum())
    minute = rng.integers(60); sec = rng.integers(60)
    ts = day + pd.Timedelta(hours=int(hour), minutes=int(minute), seconds=int(sec))
    city = "Almaty" if rng.random() < 0.6 else "Astana"
    district = rng.choice(districts[city])
    outage = day.day in (9, 10, 11)
    weather = rng.choice(["clear", "rain", "snow"], p=[.72, .2, .08])
    tariff = rng.choice(["Economy", "Comfort", "Business"], p=[.72, .22, .06])

    # local demand / supply near the pickup point (2-3 km radius)
    dem_level = w[hour] / (we if weekend else wd).mean()
    orders_nearby = max(1, int(rng.poisson(6 * dem_level)))
    sup_level = supply[hour] / supply.mean() * (0.85 if weather == "snow" else 1.0) * (0.45 if outage else 1)
    drivers_nearby = int(rng.poisson(7 * sup_level))
    ratio = drivers_nearby / orders_nearby

    # pickup wait (minutes): ~3 min when supply is enough, grows when drivers per order fall
    rush_traffic = 1.3 if (not weekend and dem_level > 1.3) else 1.0  # pickup drive slower in jams
    mean_wait = (1.6 + 1.5 / (ratio + 0.3)) * rush_traffic
    wait = rng.gamma(shape=3.0, scale=mean_wait / 3.0)

    # status: no driver / client cancels more often when the wait is long
    p_nodrv = min(0.6, 0.01 + 0.12 * max(0, 1.1 - ratio))
    p_cancel = min(0.5, 0.025 + 0.015 * max(0, wait - 3))
    u = rng.random()
    status = "no_driver_found" if u < p_nodrv else ("cancelled_by_client" if u < p_nodrv + p_cancel else "completed")

    # trip and price (anchored on 2-4 km ~720 KZT, 9-12 km ~1,517 KZT)
    km = float(np.clip(rng.lognormal(np.log(5.5), 0.55), 0.8, 35))
    speed = rng.normal(28 if dem_level < 1.3 else 19, 4)  # km/h; slower in rush hour
    trip_min = km / max(speed, 8) * 60 + rng.normal(3, 1)
    surge = 1.0 if ratio >= 1.2 else round(float(np.clip(1 + (1.2 - ratio) * 0.35 + rng.normal(0, .05), 1, 2.6)), 1)
    t_mult = {"Economy": 1.0, "Comfort": 1.28, "Business": 1.85}[tariff]
    price = (370 + 103 * km) * t_mult * surge * (0.93 if city == "Astana" else 1.0)
    price = round(price / 10) * 10
    payment = rng.choice(["card", "cash", "Kaspi QR"], p=[.55, .2, .25])
    rows.append(dict(order_id=f"YG-{100000+i}", created_at=ts, city=city, district=district, tariff=tariff,
                     weather=weather, drivers_nearby=drivers_nearby, orders_nearby=orders_nearby,
                     surge_multiplier=surge, wait_min=round(wait, 1),
                     trip_km=round(km, 1) if status == "completed" else np.nan,
                     trip_min=round(trip_min) if status == "completed" else np.nan,
                     price_kzt=price if status == "completed" else np.nan,
                     payment=payment, status=status))
df = pd.DataFrame(rows).sort_values("created_at").reset_index(drop=True)

# ---- make it dirty on purpose (like a real export) ----
raw = df.copy().astype(object)
idx = rng.permutation(len(raw))
def pick(k):
    global idx
    out, idx = idx[:k], idx[k:]
    return out
fmt = raw["created_at"].map(lambda t: t.strftime("%Y-%m-%d %H:%M:%S"))
for j in pick(900): fmt[j] = raw.at[j, "created_at"].strftime("%d.%m.%Y %H:%M")
for j in pick(400): fmt[j] = raw.at[j, "created_at"].strftime("%m/%d/%Y %I:%M %p")
raw["created_at"] = fmt
city_var = {"Almaty": ["Алматы", "almaty ", "ALMATY", "Алма-Ата"], "Astana": ["Астана", "astana", "Nur-Sultan", "ASTANA "]}
for j in pick(700): raw.at[j, "city"] = rng.choice(city_var[df.at[j, "city"]])
for j in pick(300): raw.at[j, "tariff"] = str(raw.at[j, "tariff"]).lower()
for j in pick(250): raw.at[j, "tariff"] = {"Economy": "Эконом", "Comfort": "Комфорт", "Business": "Бизнес"}[df.at[j, "tariff"]]
for j in pick(350): raw.at[j, "wait_min"] = f"{df.at[j,'wait_min']} мин"
for j in pick(150): raw.at[j, "wait_min"] = f"{int(round(df.at[j,'wait_min']*60))} sec"
for j in pick(60):  raw.at[j, "wait_min"] = ""
for j in pick(8):   raw.at[j, "wait_min"] = rng.choice([-1, 999, 0])
for j in pick(80):  raw.at[j, "weather"] = ""
for j in pick(40):  raw.at[j, "drivers_nearby"] = ""
for j in [k for k in pick(500) if df.at[k, "status"] == "completed"]:
    raw.at[j, "price_kzt"] = f"{int(df.at[j,'price_kzt']):,} тг".replace(",", " ")
for j in pick(5):
    if df.at[j, "status"] == "completed": raw.at[j, "price_kzt"] = 1_000_000
for j in pick(200): raw.at[j, "status"] = {"completed": "Completed", "cancelled_by_client": "CANCELLED_BY_CLIENT", "no_driver_found": "no driver"}[df.at[j, "status"]]
dups = raw.sample(90, random_state=7)
raw = pd.concat([raw, dups]).sort_index(kind="stable").reset_index(drop=True)
raw.to_csv("data_raw.csv", index=False, encoding="utf-8")
print("rows:", len(raw), "cols:", raw.shape[1])
