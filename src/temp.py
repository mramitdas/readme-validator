# utils/sequence_reset.py - Utility to reset auto-increment sequences after manual imports

import asyncio
from sqlalchemy import text
from db.database import engine  # Use sync engine for simplicity (from your db.py with sync fallback)

async def reset_sequence(table_name: str, sequence_name: str = None):
    """
    Reset the auto-increment sequence for a table to max(id) + 1.
    - table_name: e.g., 'incestflix'
    - sequence_name: Defaults to '{table_name}_id_seq'; override if custom.
    """
    if sequence_name is None:
        sequence_name = f"{table_name}_id_seq"

    async with engine.begin() as conn:  # Async transactional context (auto-commits)
        # Query max ID
        max_id_query = text(f"SELECT COALESCE(MAX(id), 0) + 1 FROM {table_name}")
        result = await conn.execute(max_id_query)
        next_id = result.scalar()

        # Reset sequence
        reset_query = text(f"SELECT setval('{sequence_name}', :next_id, false)")
        await conn.execute(reset_query, {"next_id": next_id})
        # No explicit commit needed: begin() auto-commits on successful exit

    print(f"✅ Sequence '{sequence_name}' reset to {next_id} for table '{table_name}'.")
    
# Usage: Run this in a shell or add to a route/startup
if __name__ == "__main__":
    asyncio.run(reset_sequence("incestflix"))  # For incestflix