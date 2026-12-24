"""Günlük EMA 50/100/200/250 bildirimi."""
import ema_report

if __name__ == "__main__":
    ema_report.run(ema_report.daily_closes, (50, 100, 200, 250), "DAILY_CHANNEL_ID")
