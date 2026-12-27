"""Local tamper-evident journal for this edition; not an external trust anchor."""
import hashlib
import hmac
import sqlite3
import struct

ZERO_HEAD = '0' * 64
DOMAIN = b'AntiTroll/journal/v1\0'

def entry_digest(number, previous, payload):
    if not isinstance(previous, str) or len(previous) != 64:
        raise ValueError('invalid journal head')
    parent = bytes.fromhex(previous)
    if len(parent) != 32:
        raise ValueError('invalid journal head')
    header = struct.pack('>Q', number) + parent
    return hashlib.sha256(DOMAIN + header + payload.encode('utf-8')).hexdigest()

def record(connection, payload):
    """Participate in the caller's transaction; do not commit independently."""
    if not connection.in_transaction:
        raise RuntimeError('journal transaction required')
    number = connection.execute('SELECT COALESCE(MAX(seq), 0) FROM audit').fetchone()[0]
    parent = ZERO_HEAD
    if number:
        parent = connection.execute('SELECT hash FROM audit WHERE seq=?', (number,)).fetchone()[0]
    number += 1
    checksum = entry_digest(number, parent, payload)
    connection.execute('INSERT INTO audit(seq,payload,hash) VALUES (?,?,?)',
                       (number, payload, checksum))
    return checksum

def verify_history(connection, expected):
    if not isinstance(expected, str):
        return False
    parent, next_number = ZERO_HEAD, 1
    try:
        records = connection.execute('SELECT seq,payload,hash FROM audit ORDER BY seq ASC')
        for number, payload, checksum in records:
            if number != next_number or not hmac.compare_digest(
                    entry_digest(number, parent, payload), checksum):
                return False
            parent = checksum
            next_number += 1
        return hmac.compare_digest(parent, expected)
    except (sqlite3.Error, TypeError, ValueError, AttributeError, OverflowError, struct.error):
        return False
