# MyPortfolio

Eski portföy betikleri. EMA bildirimlerinin güncel hâli `financial_reports` deposunda (`ema_alerts/`).

| Dosya | Ne yapar |
|---|---|
| `notif_to_discord.py` | Hisse günlük EMA 50/100/200/250'nin altındaysa Discord'a tablo gönderir |
| `notif_to_discord_weekly.py` | Haftalık EMA 50/100/200 için aynısı |
| `run_streamlit.py` | Fiyat grafiği ve PyCaret modelinin sayfasını açar |

## Bildirimler

`pip install -r requirements.txt` (Python 3.10+), sonra betiklerin çalıştığı klasöre `discord.csv` konur (repoya girmez):

```csv
ticker,stock_count,buy_all_emas
FROTO.IS,10,1
```

`buy_all_emas` 1 ise bütün EMA'lara, değilse yalnızca en uzununa bakılır. `stock_count` kullanılmıyor.
Ortam değişkenleri: `DISCORD_TOKEN`, `DAILY_CHANNEL_ID`, `WEEKLY_CHANNEL_ID`.

## Tahmin sayfası

`pip install -r requirements-forecast.txt` (Python 3.10 ya da 3.11), sonra `python run_streamlit.py`.

Model aynı günün en yüksek, en düşük ve ortalama fiyatından o günün kapanışını bulur. Geleceği tahmin etmez; yatırım
kararı için kullanma.

## Test

```bash
pip install -r requirements-dev.txt
pytest
```
