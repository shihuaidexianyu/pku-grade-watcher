"""
通知模块 - 支持 SMTP 邮件与控制台通知。
"""

import smtplib
import ssl
import requests
from abc import ABC, abstractmethod
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from html import escape
from typing import Optional, Dict, Any

from grade_colors import grade_color_style
from models import Course


class BaseNotifier(ABC):
    """通知器基类"""
    
    @abstractmethod
    def send(self, title: str, content: str, course: Optional[Course] = None) -> bool:
        """
        发送通知
        
        Args:
            title: 通知标题
            content: 通知内容
            course: 相关课程信息（可选）
            
        Returns:
            bool: 发送是否成功
        """
        pass


class NtfyNotifier(BaseNotifier):
    """Ntfy 通知器（支持自定义服务器、鉴权与 Markdown）"""

    def __init__(
        self,
        base_url: str,
        topic: str,
        username: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None,
        priority: str = "default",
        timeout: int = 10,
    ):
        self.base_url = (base_url or "https://ntfy.sh").rstrip("/")
        self.topic = topic
        self.username = username
        self.password = password
        self.token = token
        self.priority = priority
        self.timeout = int(timeout)

    def _build_course_lines(self, course: Course) -> list[str]:
        lines: list[str] = []

        def _append(label: str, value: object):
            val = "" if value is None else str(value).strip()
            if val:
                lines.append(f"{label}：{val}")

        _append("课程", course.course_name)
        _append("课程时间", course.term)
        _append("学分", course.credit)
        _append("百分制成绩", course.grade)
        _append("GPA", course.gpa)

        return lines

    def send(self, title: str, content: str, course: Optional[Course] = None) -> bool:
        """发送 Ntfy 通知"""
        try:
            url = f"{self.base_url}/{self.topic}"

            headers = {
                "Title": title,
                "Priority": self.priority,
                "Markdown": "yes",
            }

            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            final_content = content
            if course:
                lines = self._build_course_lines(course)
                if lines:
                    final_content = "\n".join(lines)

            auth = None
            if self.username and self.password:
                auth = (self.username, self.password)

            response = requests.post(
                url,
                data=final_content.encode("utf-8"),
                headers=headers,
                auth=auth,
                timeout=self.timeout,
            )
            response.raise_for_status()

            print(f"Ntfy 通知发送成功: {title}")
            return True
        except Exception as e:
            print(f"Ntfy 通知发送失败: {e}")
            return False


class EmailNotifier(BaseNotifier):
    """邮件通知器"""
    
    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        username: str,
        password: str,
        from_email: str,
        to_email: str,
        security: str = "starttls",
        timeout: int = 20,
    ):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.to_email = to_email
        self.security = (security or "starttls").lower()
        self.timeout = timeout
    
    def send(self, title: str, content: str, course: Optional[Course] = None) -> bool:
        """发送邮件通知"""
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = self.from_email
            msg['To'] = self.to_email
            msg['Subject'] = title
            
            # 构建邮件内容
            email_content = self._build_email_content(content, course)
            msg.attach(MIMEText(email_content, 'html', 'utf-8'))
            
            # 发送邮件
            # security:
            # - starttls: 先建立明文连接再升级 TLS（常见 587）
            # - ssl: 直接 SSL/TLS（常见 465）
            # - plain: 不加密（不推荐，仅用于内网/调试）
            if self.security == "ssl":
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(
                    self.smtp_server,
                    self.smtp_port,
                    timeout=self.timeout,
                    context=context,
                ) as server:
                    server.login(self.username, self.password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(
                    self.smtp_server,
                    self.smtp_port,
                    timeout=self.timeout,
                ) as server:
                    server.ehlo()
                    if self.security == "starttls":
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                        server.ehlo()
                    server.login(self.username, self.password)
                    server.send_message(msg)
            
            print(f"邮件通知发送成功: {title}")
            return True
            
        except Exception as e:
            print(f"邮件通知发送失败: {e}")
            return False
    
    def _build_email_content(self, content: str, course: Optional[Course] = None) -> str:
        """构建邮件HTML内容"""

        # 邮件客户端对 CSS 支持差异很大，因此尽量使用“内联样式 + 结构简单”的方式。
        # 课程通知使用一张紧凑成绩卡，避免营销邮件式头图和后台表格混在一起。
        def _safe(v: object) -> str:
            return escape("" if v is None else str(v))

        message_html = f"""
                                    <div style="font-size:13px;line-height:1.7;color:#4b5563;white-space:pre-wrap;word-break:break-word;">{_safe(content)}</div>
                                """

        if course:
            grade_style = grade_color_style(course.grade)
            strip_style = grade_style.inline_background_style()
            metadata = f"GPA {_safe(course.gpa)} · {_safe(course.credit)} 学分 · {_safe(course.term)}"
            card_body = f"""
                            <div class="course-score-card" style="background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;">
                                <div class="gpa-grade-strip" style="height:14px;{strip_style}"></div>
                                <div style="padding:18px;">
                                    <table role="presentation" cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse;">
                                        <tr>
                                            <td style="vertical-align:top;padding-right:14px;">
                                                <div style="font-size:12px;line-height:1.35;color:#6b7280;font-weight:650;">成绩更新</div>
                                                <div style="margin-top:6px;font-size:20px;line-height:1.35;color:#111827;font-weight:750;word-break:break-word;">{_safe(course.course_name)}</div>
                                                <div style="margin-top:10px;font-size:13px;line-height:1.45;color:#6b7280;">{metadata}</div>
                                            </td>
                                            <td style="width:132px;vertical-align:top;text-align:right;">
                                                <div style="font-size:42px;line-height:1;color:#111827;font-weight:800;">{_safe(course.grade)}</div>
                                            </td>
                                        </tr>
                                    </table>
                                </div>
                            </div>
                        """
        else:
            card_body = f"""
                            <div style="margin-top:12px;background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;box-shadow:0 12px 28px rgba(15,23,42,0.08);">
                                <div style="padding:18px;">
                                    {message_html}
                                </div>
                            </div>
                        """

        html_template = """
                <!doctype html>
                <html lang="zh-CN">
                <head>
                    <meta charset="utf-8" />
                    <meta name="viewport" content="width=device-width, initial-scale=1" />
                    <meta name="color-scheme" content="light dark" />
                    <title>北大成绩监控通知</title>
                    <style>
                        @keyframes rainbow-moving {{
                            0% {{ background-position-x: 0; }}
                            100% {{ background-position-x: -1000px; }}
                        }}
                    </style>
                </head>
                <body style="margin:0;padding:0;background:#f3f4f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#111827;">
                    <div style="max-width:560px;margin:0 auto;padding:24px 12px;">
                        {card_body}

                        {message_block}

                    </div>
                </body>
                </html>
                """

        message_block = ""
        if not course and content:
            message_block = f"""
                        <div style="margin-top:12px;background:#ffffff;border:1px solid #e5e7eb;border-radius:10px;">
                            <div style="padding:14px 16px;">
                                {message_html}
                            </div>
                        </div>
                        """
        
        return html_template.format(card_body=card_body, message_block=message_block)


class ConsoleNotifier(BaseNotifier):
    """控制台通知器（用于测试）"""
    
    def send(self, title: str, content: str, course: Optional[Course] = None) -> bool:
        """在控制台输出通知"""
        print(f"\n{'='*50}")
        print(f"通知标题: {title}")
        print(f"通知内容: {content}")
        if course:
            print(f"课程信息: {course.course_name} - {course.grade}")
        print(f"{'='*50}\n")
        return True


class MultiNotifier(BaseNotifier):
    """多通道通知器 - 支持同时使用多种通知方式"""
    
    def __init__(self):
        self.notifiers = []
    
    def add_notifier(self, notifier: BaseNotifier):
        """添加通知器"""
        self.notifiers.append(notifier)
    
    def send(self, title: str, content: str, course: Optional[Course] = None) -> bool:
        """发送通知到所有注册的通知器"""
        success_count = 0
        
        for notifier in self.notifiers:
            try:
                if notifier.send(title, content, course):
                    success_count += 1
            except Exception as e:
                print(f"通知器 {type(notifier).__name__} 发送失败: {e}")
        
        # 只要有一个成功就认为成功
        return success_count > 0


def create_notifier_from_config(config: Dict[str, Any]) -> Optional[BaseNotifier]:
    """根据配置创建通知器"""
    notifier_type = config.get('type', '').lower()

    def _build_ntfy_notifier() -> Optional[NtfyNotifier]:
        topic = config.get("ntfy_topic")
        if not topic:
            return None
        return NtfyNotifier(
            base_url=config.get("ntfy_url", "https://ntfy.sh"),
            topic=topic,
            username=config.get("ntfy_username"),
            password=config.get("ntfy_password"),
            token=config.get("ntfy_token"),
            priority=config.get("ntfy_priority", "default"),
            timeout=int(config.get("ntfy_timeout", 10)),
        )

    if notifier_type == 'ntfy':
        return _build_ntfy_notifier()

    if notifier_type == 'email' and all(k in config for k in
        ['smtp_server', 'smtp_port', 'email_username', 'email_password', 'from_email', 'to_email']):
        return EmailNotifier(
            smtp_server=config['smtp_server'],
            smtp_port=config['smtp_port'],
            username=config['email_username'],
            password=config['email_password'],
            from_email=config['from_email'],
            to_email=config['to_email'],
            security=config.get('smtp_security', 'starttls'),
            timeout=int(config.get('smtp_timeout', 20)),
        )
    
    elif notifier_type == 'console':
        return ConsoleNotifier()
    
    elif notifier_type == 'multi':
        multi_notifier = MultiNotifier()

        enable_email = config.get("enable_email")
        if enable_email is None:
            enable_email = all(k in config for k in ['smtp_server', 'smtp_port', 'email_username', 'email_password', 'from_email', 'to_email'])

        enable_ntfy = bool(config.get("enable_ntfy"))

        if enable_ntfy:
            ntfy_notifier = _build_ntfy_notifier()
            if ntfy_notifier:
                multi_notifier.add_notifier(ntfy_notifier)

        # 添加邮件通知
        if enable_email and all(k in config for k in ['smtp_server', 'smtp_port', 'email_username', 
                                   'email_password', 'from_email', 'to_email']):
            multi_notifier.add_notifier(EmailNotifier(
                smtp_server=config['smtp_server'],
                smtp_port=config['smtp_port'],
                username=config['email_username'],
                password=config['email_password'],
                from_email=config['from_email'],
                to_email=config['to_email'],
                security=config.get('smtp_security', 'starttls'),
                timeout=int(config.get('smtp_timeout', 20)),
            ))

        # 可选：同时输出到控制台
        if config.get('console'):
            multi_notifier.add_notifier(ConsoleNotifier())
        
        return multi_notifier if multi_notifier.notifiers else None
    
    return None
