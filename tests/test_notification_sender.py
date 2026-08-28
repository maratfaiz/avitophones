from app.services.notification_sender import EmailSender, TelegramSender, get_notification_sender


def test_telegram_sender_falls_back_to_log_without_bot_token():
    sender = TelegramSender()
    sender.send("@someone", "hello")  # must not raise


def test_email_sender_is_a_no_op_placeholder():
    sender = EmailSender()
    sender.send("a@example.com", "hello")  # must not raise


def test_factory_returns_telegram_for_telegram_channel():
    assert isinstance(get_notification_sender("telegram"), TelegramSender)


def test_factory_defaults_to_email_for_other_channels():
    assert isinstance(get_notification_sender("email"), EmailSender)
