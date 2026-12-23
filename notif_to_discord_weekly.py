"""Haftalık EMA 50/100/200 bildirimi."""
import ema_report

if __name__ == "__main__":
    ema_report.run(ema_report.weekly_closes, (50, 100, 200), "WEEKLY_CHANNEL_ID")
