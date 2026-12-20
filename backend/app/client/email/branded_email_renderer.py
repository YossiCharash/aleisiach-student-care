from html import escape
from pathlib import Path
from string import Template

from backend.app.configuration.email.email_settings import EmailSettings
from backend.app.schema.client.email.rendered_email import RenderedEmail
from backend.app.schema.service.invitation_message import InvitationMessage
from backend.app.schema.service.password_reset_message import PasswordResetMessage

_INVITE_SUBJECT = "הזמנה למערכת עלי שיח"
_RESET_SUBJECT = "איפוס סיסמה — עלי שיח"
_NO_REPLY = "הודעה זו נשלחה באופן אוטומטי — נא לא להשיב להודעה זו."
_IGNORE = "אם ההודעה הגיעה אליך בטעות, ניתן להתעלם ממנה."
_HOURS_PER_DAY = 24
_TEMPLATE = Template(
    (Path(__file__).parent / "templates" / "branded_email.html").read_text(encoding="utf-8")
)


class BrandedEmailRenderer:
    def __init__(self, settings: EmailSettings) -> None:
        self._settings = settings

    def invitation(self, message: InvitationMessage) -> RenderedEmail:
        heading = f"הוזמנת למערכת {self._settings.app_name}"
        lead = (
            "נוצר עבורך חשבון במערכת לניהול תיק מקבל שרות. "
            "להשלמת ההרשמה ובחירת שם משתמש וסיסמה, לחצו על הכפתור:"
        )
        notes = [
            f"הקישור תקף ל-{self._validity(message.valid_hours)} ומיועד להרשמה חד-פעמית בלבד.",
            "אם קיבלת כמה הזמנות, רק הקישור שבהודעה האחרונה פעיל.",
            "לאחר ההרשמה נכנסים למערכת, בכל פעם, בכתובת הקבועה:",
        ]
        html = self._document(heading, lead, "השלמת הרשמה", message.link, notes)
        text = self._text(heading, lead, "להשלמת ההרשמה", message.link, notes)
        return RenderedEmail(subject=_INVITE_SUBJECT, text_body=text, html_body=html)

    def password_reset(self, message: PasswordResetMessage) -> RenderedEmail:
        heading = "בקשת איפוס סיסמה"
        account = f"{message.username} · {message.institution_name}"
        lead = (
            f"התקבלה בקשה לאיפוס סיסמה עבור החשבון {account}. " "לבחירת סיסמה חדשה, לחצו על הכפתור:"
        )
        notes = [
            f"הקישור תקף ל-{self._validity(message.valid_hours)} ומיועד לשימוש חד-פעמי.",
            f"שם המשתמש שלך: {message.username}",
            "לאחר האיפוס נכנסים למערכת בכתובת הקבועה:",
        ]
        html = self._document(heading, lead, "איפוס סיסמה", message.link, notes)
        text = self._text(heading, lead, "לאיפוס הסיסמה", message.link, notes)
        return RenderedEmail(subject=_RESET_SUBJECT, text_body=text, html_body=html)

    @staticmethod
    def _validity(hours: int) -> str:
        days, remainder = divmod(hours, _HOURS_PER_DAY)
        return f"{days} ימים" if days > 1 and remainder == 0 else f"{hours} שעות"

    def _document(
        self, heading: str, lead: str, button_label: str, link: str, notes: list[str]
    ) -> str:
        return _TEMPLATE.substitute(
            app_name=escape(self._settings.app_name),
            logo_url=escape(self._settings.logo_url),
            heading=escape(heading),
            lead=escape(lead),
            button_label=escape(button_label),
            link=escape(link),
            notes="<br>".join(escape(note) for note in notes),
            login_url=escape(self._settings.login_url),
            no_reply=escape(_NO_REPLY),
            ignore=escape(_IGNORE),
        )

    def _text(self, heading: str, lead: str, action_label: str, link: str, notes: list[str]) -> str:
        return (
            f"{heading}\n\n{lead}\n\n{action_label}:\n{link}\n\n"
            + "\n".join(notes)
            + f"\n{self._settings.login_url}\n\n"
            f"{_NO_REPLY}\n{_IGNORE}\n\n{self._settings.app_name} · ליווי וקידום אישי"
        )
