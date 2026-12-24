"""生成匿名身份凭证并计算用于存储的哈希。"""

import hashlib
import secrets


def generate_anonymous_token() -> str:
    """生成随机凭证；原始凭证仅保存在客户端 Cookie 中。"""
    return secrets.token_hex(32)


def hash_token(token: str) -> str:
    """计算凭证的 SHA-256 哈希，供数据库查询和保存。"""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
