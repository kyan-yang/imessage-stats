#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "matplotlib",
#     "numpy",
#     "scipy",
# ]
# ///
"""Generate a histogram of reply times to iMessages."""

import os
import sqlite3
from datetime import datetime, timezone
from typing import List, Tuple

import matplotlib.pyplot as plt
import numpy as np
from scipy import stats


def get_messages_db_path() -> str:
    home_dir = os.path.expanduser("~")
    return os.path.join(home_dir, "Library/Messages/chat.db")


def get_all_messages() -> List[Tuple[int, int, bool]]:
    """Fetch all messages with chat_id, timestamp, and is_from_me."""
    db_path = get_messages_db_path()
    
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Messages database not found at {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    query = """
    SELECT 
        cmj.chat_id,
        m.date,
        m.is_from_me
    FROM message m
    INNER JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
    WHERE m.date IS NOT NULL
    ORDER BY cmj.chat_id, m.date
    """
    
    cursor.execute(query)
    results = cursor.fetchall()
    conn.close()
    
    return results


def calculate_reply_times(messages: List[Tuple[int, int, bool]]) -> List[float]:
    """Calculate reply times in seconds for messages I sent after receiving one."""
    reply_times = []
    
    prev_chat_id = None
    prev_date = None
    prev_is_from_me = None
    
    for chat_id, date, is_from_me in messages:
        if prev_chat_id == chat_id and prev_is_from_me == 0 and is_from_me == 1:
            date_ns = date
            prev_date_ns = prev_date
            reply_time_s = (date_ns - prev_date_ns) / 1_000_000_000
            
            if reply_time_s > 0:
                reply_times.append(reply_time_s)
        
        prev_chat_id = chat_id
        prev_date = date
        prev_is_from_me = is_from_me
    
    return reply_times


def create_kde_plot(reply_times: List[float]) -> None:
    """Create a KDE plot with logarithmic x-axis."""
    plt.rcParams['font.family'] = 'Arial'
    
    log_times = np.log10(reply_times)
    
    kde = stats.gaussian_kde(log_times)
    
    x_log = np.linspace(log_times.min(), log_times.max(), 500)
    y = kde(x_log)
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    ax.fill_between(10**x_log, y, alpha=0.7, color='#4444EE')
    ax.plot(10**x_log, y, color='#3333CC', linewidth=1.5)
    
    ax.set_xscale('log')
    ax.set_xlim(min(reply_times), max(reply_times))
    ax.set_xlabel('reply time (s)', fontweight='bold', labelpad=10)
    ax.set_ylabel('probability density', fontweight='bold', labelpad=10)
    
    def format_time(seconds: float) -> str:
        if seconds < 60:
            return f'{seconds:.1f}s'
        elif seconds < 3600:
            return f'{seconds/60:.1f}m'
        elif seconds < 86400:
            return f'{seconds/3600:.1f}h'
        else:
            return f'{seconds/86400:.1f}d'
    
    min_time, max_time = min(reply_times), max(reply_times)
    tick_values = [min_time, 0.25, 1, 4, 16, 60, 240, 960, 3600, 4*3600, 16*3600, 64*3600, 256*3600, max_time]
    tick_labels = [format_time(min_time), '0.25s', '1s', '4s', '16s', '1m', '4m', '16m', '1h', '4h', '16h', '2.67d', '10.67d', format_time(max_time)]
    ax.set_xticks(tick_values)
    ax.set_xticklabels(tick_labels, fontweight='medium', fontsize=11)
    for label in ax.get_yticklabels():
        label.set_fontweight('medium')
        label.set_fontsize(11)
    
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.minorticks_off()
    ax.set_ylim(bottom=0)
    
    plt.tight_layout()
    plt.savefig('reply_time_kde.png', dpi=150)
    plt.show()
    
    print(f"Total replies analyzed: {len(reply_times)}")
    print("KDE plot saved to reply_time_kde.png")


def main():
    print("Fetching messages from iMessage database...")
    messages = get_all_messages()
    print(f"Found {len(messages)} messages")
    
    print("Calculating reply times...")
    reply_times = calculate_reply_times(messages)
    print(f"Found {len(reply_times)} reply events")
    
    print("Creating KDE plot...")
    create_kde_plot(reply_times)


if __name__ == "__main__":
    main()
