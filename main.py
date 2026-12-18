"""Demo: python main.py"""
from notifyhub import ChannelType, ChannelFactory, MessageBuilder, NotificationService, Priority
from notifyhub.adapters import EmailChannel, SmsChannel, TelegramChannel
from notifyhub.behavioral import (CommandQueue, FallbackStrategy, NotEmptyHandler,
                                  ProfanityHandler, SendCommand, StatsObserver, TruncateHandler)
from notifyhub.decorators import LoggingChannel, RateLimitedChannel, RetryChannel
from notifyhub.providers import SmsGateway, SmtpClient, TelegramBotApi

log: list[str] = []
# flaky SMTP: fails twice, Retry decorator recovers
email = LoggingChannel(RetryChannel(EmailChannel(SmtpClient(fail_times=2))), log)
sms = LoggingChannel(RateLimitedChannel(SmsChannel(SmsGateway(available=False)), 5), log)
tg = LoggingChannel(TelegramChannel(TelegramBotApi()), log)
push = ChannelFactory().create(ChannelType.PUSH)

chain = NotEmptyHandler(); chain.set_next(ProfanityHandler()).set_next(TruncateHandler(500))
service = NotificationService([sms, email, tg], FallbackStrategy(), chain)
stats = StatsObserver()
service.bus.subscribe("delivered", stats); service.bus.subscribe("failed", stats)

msg = (MessageBuilder().to("user@example.com").subject("Hello")
       .body("Your order #42 has shipped").priority(Priority.HIGH).build())
queue = CommandQueue()
queue.add(SendCommand(service, msg))
for res in queue.run_all():
    for r in res:
        print(r)
print("\n".join(log))
print(f"stats: sent={stats.sent}, failed={stats.failed}")
