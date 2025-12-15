# iMessage Stats

Scripts to visualize your iMessage data with graphs and charts.

## Requirements

- macOS with Messages app
- Full Disk Access granted to your terminal (System Settings → Privacy & Security → Full Disk Access)
- [uv](https://docs.astral.sh/uv/) for running scripts

## Scripts

### `reply_time.py`

Generates a KDE (kernel density estimation) plot showing the distribution of how long it takes you to reply to messages.

```bash
uv run reply_time.py
```

Outputs: `reply_time_kde.png`
