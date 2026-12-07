from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat import ChatMessage, ChatSession


class ChatRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_session(
        self, user_id: UUID, title: str, topic_category: str = "general"
    ) -> ChatSession:
        chat_session = ChatSession(
            user_id=user_id, title=title, topic_category=topic_category
        )
        self.session.add(chat_session)
        await self.session.commit()
        await self.session.refresh(chat_session)
        return chat_session

    async def list_sessions(self, user_id: UUID, limit: int = 30) -> list[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(desc(ChatSession.updated_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_session_with_messages(
        self, session_id: UUID, user_id: UUID
    ) -> ChatSession | None:
        stmt = (
            select(ChatSession)
            .options(selectinload(ChatSession.messages))
            .where(ChatSession.id == session_id, ChatSession.user_id == user_id)
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add_message(
        self,
        *,
        session_id: UUID,
        sender: str,
        content: str,
        retrieved_sources: list[dict] | None = None,
        token_usage: dict | None = None,
    ) -> ChatMessage:
        message = ChatMessage(
            session_id=session_id,
            sender=sender,
            content=content,
            retrieved_sources=retrieved_sources,
            token_usage=token_usage,
        )
        self.session.add(message)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def delete_session(self, chat_session: ChatSession) -> None:
        await self.session.delete(chat_session)
        await self.session.commit()
