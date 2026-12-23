"""模型使用的 SQLAlchemy 类型；按数据库方言选择实际实现。"""

from sqlalchemy import JSON, Uuid

from db.backends.postgresql.types import POSTGRES_JSONB

UUID_TYPE = Uuid(as_uuid=False)
JSON_TYPE = JSON().with_variant(POSTGRES_JSONB, "postgresql")