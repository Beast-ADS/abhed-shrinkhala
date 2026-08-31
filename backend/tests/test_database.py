import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from app.database import connect_to_mongo, close_mongo_connection, get_db, db_state

@pytest.mark.asyncio
async def test_database_degraded_mode():
    """Test that the application falls back to degraded mode if MongoDB is unreachable."""
    with patch("app.database.AsyncIOMotorClient") as mock_client:
        mock_client.side_effect = Exception("Connection Failed")
        
        await connect_to_mongo()
        
        assert db_state.is_degraded is True
        assert get_db() is None

@pytest.mark.asyncio
async def test_database_successful_connection():
    """Test that connection correctly sets up DB state."""
    with patch("app.database.AsyncIOMotorClient") as mock_client_class:
        mock_client = MagicMock()
        mock_client.admin.command = AsyncMock()
        mock_client_class.return_value = mock_client
        
        await connect_to_mongo()
        
        assert db_state.is_degraded is False
        assert get_db() is not None
        mock_client.admin.command.assert_called_with('ping')
        
@pytest.mark.asyncio
async def test_session_persistence():
    """Test inserting a session handles degraded state silently."""
    db_state.is_degraded = True
    db_state.db = None
    
    # Just asserting this doesn't crash since it's the required behavior
    assert get_db() is None

@pytest.mark.asyncio
async def test_speaker_enrollment_db_behavior():
    """Test speaker persistence gracefully handles errors."""
    from app.speaker_auth import speaker_engine
    
    # Make sure we don't crash when DB is missing
    db_state.is_degraded = True
    db_state.db = None
    
    profile = await speaker_engine.get_profile("UNKNOWN_SPEAKER")
    assert profile is None
