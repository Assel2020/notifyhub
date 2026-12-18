import unittest
from notifyhub import ChannelFactory, ChannelType, Config, DeliveryError, MessageBuilder, NotificationService, Priority
from notifyhub.adapters import EmailChannel, SmsChannel
from notifyhub.behavioral import *
from notifyhub.decorators import LoggingChannel, RateLimitedChannel, RetryChannel
from notifyhub.providers import SmsGateway, SmtpClient


def msg(to="a@b.kz", body="hi", p=Priority.NORMAL):
    return MessageBuilder().to(to).body(body).priority(p).build()


class Creational(unittest.TestCase):
    def test_singleton(self):
        self.assertIs(Config(), Config())

    def test_factory_all_types(self):
        f = ChannelFactory()
        for t in ChannelType:
            self.assertEqual(f.create(t).type, t)

    def test_factory_register(self):
        f = ChannelFactory(); f.register(ChannelType.SMS, lambda: EmailChannel(SmtpClient()))
        self.assertIsInstance(f.create(ChannelType.SMS), EmailChannel)

    def test_builder_requires_body(self):
        with self.assertRaises(ValueError):
            MessageBuilder().to("x").build()


class Structural(unittest.TestCase):
    def test_adapter_email_and_sms(self):
        c = SmtpClient(); self.assertTrue(EmailChannel(c).send(msg()).success)
        self.assertEqual(len(c.outbox), 1)
        g = SmsGateway(); SmsChannel(g).send(msg("+77001234567", "x" * 300))
        self.assertEqual(len(g.sent[0][1]), 160)

    def test_adapter_validation(self):
        with self.assertRaises(DeliveryError):
            EmailChannel(SmtpClient()).send(msg("not-an-email"))

    def test_retry_recovers(self):
        ch = RetryChannel(EmailChannel(SmtpClient(fail_times=2)), 3)
        self.assertEqual(ch.send(msg()).attempts, 3)

    def test_retry_gives_up(self):
        with self.assertRaises(DeliveryError):
            RetryChannel(EmailChannel(SmtpClient(fail_times=5)), 2).send(msg())

    def test_rate_limit_and_logging(self):
        log = []
        ch = LoggingChannel(RateLimitedChannel(EmailChannel(SmtpClient()), 1), log)
        ch.send(msg())
        with self.assertRaises(DeliveryError):
            ch.send(msg())
        self.assertIn("[email] OK", log)


class Behavioral(unittest.TestCase):
    def setUp(self):
        self.bad = SmsChannel(SmsGateway(available=False))
        self.good = EmailChannel(SmtpClient())

    def test_fallback(self):
        r = FallbackStrategy().deliver([self.bad, self.good], msg("+7700"))
        self.assertEqual([x.success for x in r], [False, False])  # email addr invalid for 2nd
        r = FallbackStrategy().deliver([self.bad, self.good], msg("a@b.kz"))
        self.assertEqual(len(r), 2)

    def test_broadcast_collects_all(self):
        r = BroadcastStrategy().deliver([self.bad, self.good], msg("a@b.kz"))
        self.assertEqual(len(r), 2)

    def test_observer(self):
        s = NotificationService([self.good]); st = StatsObserver()
        s.bus.subscribe("delivered", st); s.send(msg())
        self.assertEqual(st.sent, 1)

    def test_chain(self):
        chain = NotEmptyHandler(); chain.set_next(ProfanityHandler())
        s = NotificationService([self.good], pipeline=chain)
        self.assertFalse(s.send(msg(body="badword here"))[0].success)
        self.assertTrue(s.send(msg())[0].success)

    def test_command_queue_priority_and_cancel(self):
        order = []
        class Svc:
            def send(self, m): order.append(m.body); return []
        q = CommandQueue()
        a = SendCommand(Svc(), msg(body="low", p=Priority.LOW))
        b = SendCommand(Svc(), msg(body="high", p=Priority.HIGH))
        c = SendCommand(Svc(), msg(body="cancelled", p=Priority.HIGH))
        for x in (a, b, c): q.add(x)
        q.cancel(c); q.run_all()
        self.assertEqual(order, ["high", "low"])


if __name__ == "__main__":
    unittest.main()
