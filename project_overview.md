# Project Overview
This project will be a few scripts you can run that will create graphs and charts of your iMessage data.

## Scripts

### `reply_time.py`

This script will create a graph of the distribution of time it takes you to reply to messages.

Example code from a different project which accesses chat.db:
```python
def get_messages_db_path() -> str:
    home_dir = os.path.expanduser("~")
    return os.path.join(home_dir, "Library/Messages/chat.db")

def extract_body_from_attributed(attributed_body):
    if attributed_body is None:
        return None
    
    try:
        decoded = attributed_body.decode('utf-8', errors='replace')
        
        if "NSNumber" in decoded:
            decoded = decoded.split("NSNumber")[0]
            if "NSString" in decoded:
                decoded = decoded.split("NSString")[1]
                if "NSDictionary" in decoded:
                    decoded = decoded.split("NSDictionary")[0]
                    decoded = decoded[6:-12]
                    return decoded
    except Exception:
        pass
    
    return None

def query_messages_db(query: str, params: tuple = ()) -> List[Dict[str, Any]]:
    try:
        db_path = get_messages_db_path()
        
        if not os.path.exists(db_path):
            return [{"error": f"Messages database not found at {db_path}"}]
        
        try:
            conn = sqlite3.connect(db_path)
        except sqlite3.OperationalError as e:
            return [{"error": f"Cannot access Messages database. Grant Full Disk Access: {str(e)}"}]
        
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    except Exception as e:
        return [{"error": str(e)}]

def get_contact_name(handle_id: int) -> str:
    if handle_id is None:
        return "Unknown"
    
    query = "SELECT id FROM handle WHERE ROWID = ?"
    results = query_messages_db(query, (handle_id,))
    
    if not results or "error" in results[0]:
        return "Unknown"
    
    return results[0].get("id", "Unknown")

def fetch_recent_conversations(hours: int = 72) -> List[Dict[str, Any]]:
    timestamp = datetime.now(timezone.utc) - timedelta(hours=hours)
    apple_epoch = datetime(2001, 1, 1, tzinfo=timezone.utc)
    seconds_since_apple_epoch = (timestamp - apple_epoch).total_seconds()
    timestamp_ns = int(seconds_since_apple_epoch * 1_000_000_000)
    
    query = """
    SELECT DISTINCT
        c.guid as chat_guid,
        c.chat_identifier,
        c.display_name,
        MAX(m.date) as last_message_date,
        COUNT(m.ROWID) as message_count
    FROM chat c
    INNER JOIN chat_message_join cmj ON c.ROWID = cmj.chat_id
    INNER JOIN message m ON cmj.message_id = m.ROWID
    WHERE m.date > ?
    GROUP BY c.guid, c.chat_identifier, c.display_name
    ORDER BY last_message_date DESC
    """
    
    results = query_messages_db(query, (timestamp_ns,))
    
    if results and "error" in results[0]:
        return []
    
    return results

def get_conversation_thread(chat_guid: str, limit: int = 50) -> List[Dict[str, Any]]:
    query = """
    SELECT
        m.ROWID,
        m.date,
        m.text,
        m.attributedBody,
        m.is_from_me,
        m.handle_id
    FROM message m
    INNER JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
    INNER JOIN chat c ON cmj.chat_id = c.ROWID
    WHERE c.guid = ?
    ORDER BY m.date DESC
    LIMIT ?
    """
    
    results = query_messages_db(query, (chat_guid, limit))
    
    if results and "error" in results[0]:
        return []
    
    messages = []
    for msg in results:
        body = msg.get("text") or extract_body_from_attributed(msg.get("attributedBody"))
        
        if body:
            apple_offset = 978307200
            msg_timestamp_ns = int(msg["date"])
            msg_timestamp_s = msg_timestamp_ns / 1_000_000_000 if len(str(msg_timestamp_ns)) > 10 else msg_timestamp_ns
            date_val = datetime.fromtimestamp(msg_timestamp_s + apple_offset, tz=timezone.utc)
            
            messages.append({
                "rowid": msg["ROWID"],
                "date": date_val,
                "text": body,
                "is_from_me": bool(msg["is_from_me"]),
                "sender": "You" if msg["is_from_me"] else get_contact_name(msg["handle_id"])
            })
    
    return list(reversed(messages))
```