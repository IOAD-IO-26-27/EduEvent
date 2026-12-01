from dataclasses import dataclass, field


@dataclass
class Attachment:
    fileName: str
    mimeType: str
    content: bytes


@dataclass
class EmailMessage:
    recipientEmail: str
    subject: str
    bodyHtml: str
    attachments: list[Attachment] = field(default_factory=list)
    messageId: str | None = None
    isSent: bool = False
