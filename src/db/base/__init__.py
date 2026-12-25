"""所有 ORM 模型共用的 SQLAlchemy 基类。"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
