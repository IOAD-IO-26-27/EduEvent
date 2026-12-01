from dataclasses import dataclass, field


@dataclass
class Attachment:
    file_name: str
    mime_type: str
    content: bytes


@dataclass
class EmailMessage:
    recipient_email: str
    subject: str
    body_html: str
    attachments: list[Attachment] = field(default_factory=list)
    message_id: str | None = None
    is_sent: bool = False
