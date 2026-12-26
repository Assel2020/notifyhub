# NotifyHub — Multi-Channel Notification and Messaging Platform
#### VIDEOEXAM ссылка

## https://youtu.be/ozi5HdWW6VQ?si=Ix_9mPDwWbpcy63V

Учебный проект по дисциплине «Паттерны проектирования ПО» (SFT6212).
Язык: **Python 3.10+**, без внешних зависимостей. Тесты: `python -m unittest discover -s tests -t .`  Демо: `python main.py`

Сервис отправляет уведомления по Email, SMS, Push и Telegram с настраиваемой стратегией доставки,
повторными попытками, фильтрами, очередью и событиями.

## Паттерны

| Тип | Паттерн | Где | Зачем |
|---|---|---|---|
| Creational | Singleton | `creational.Config` | единая конфигурация |
| Creational | Factory Method | `creational.ChannelFactory` | создание каналов по типу, расширяется через `register()` (OCP) |
| Creational | Builder | `creational.MessageBuilder` | пошаговое создание неизменяемого `Message` |
| Structural | Adapter | `adapters.py` | SMTP/SMS/FCM/Telegram SDK с разными API приводятся к `Channel` |
| Structural | Decorator | `decorators.py` | Logging, Retry, RateLimit без наследования |
| Structural | Facade | `facade.NotificationService` | единая точка входа в подсистему |
| Behavioral | Strategy | `behavioral.Broadcast/FallbackStrategy` | способ доставки меняется на лету |
| Behavioral | Observer | `behavioral.EventBus`, `StatsObserver` | события `delivered` / `failed` |
| Behavioral | Chain of Responsibility | `NotEmpty → Profanity → Truncate` | цепочка проверок перед отправкой |
| Behavioral | Command | `SendCommand`, `CommandQueue` | очередь с приоритетами и отменой |
| Behavioral | Template Method | `channels.Channel.send` | общий алгоритм validate → format → deliver |

## SOLID
- **S** — каждый класс отвечает за одно (адаптер за канал, фильтр за одну проверку).
- **O** — новый канал/стратегия/фильтр добавляется без правки существующего кода.
- **L** — любой `Channel` (в т.ч. декорированный) взаимозаменяем.
- **I** — маленькие интерфейсы: `Channel`, `DeliveryStrategy`, `Handler`, `Command`.
- **D** — `NotificationService` зависит от абстракций, а не от конкретных SDK.

## Диаграмма
```mermaid
classDiagram
    class Channel{<<abstract>> +send() validate() format() deliver()}
    Channel <|-- EmailChannel
    Channel <|-- SmsChannel
    Channel <|-- PushChannel
    Channel <|-- TelegramChannel
    Channel <|-- ChannelDecorator
    ChannelDecorator <|-- LoggingChannel
    ChannelDecorator <|-- RetryChannel
    ChannelDecorator <|-- RateLimitedChannel
    EmailChannel ..> SmtpClient : adapts
    SmsChannel ..> SmsGateway : adapts
    NotificationService o-- Channel
    NotificationService o-- DeliveryStrategy
    NotificationService o-- Handler
    NotificationService o-- EventBus
    DeliveryStrategy <|-- BroadcastStrategy
    DeliveryStrategy <|-- FallbackStrategy
    CommandQueue o-- SendCommand
    SendCommand ..> NotificationService
```

## Рефакторинг (до → после)
Исходная версия — один `if/elif` по типу канала внутри `send()` с прямыми вызовами SDK.
Проблемы: нарушение OCP/SRP, невозможность тестировать, дублирование retry/логирования.
Решение: Factory + Adapter + Decorator + Strategy → код расширяем, покрыт 14 тестами.

## Структура
```
notifyhub/  models, providers (fake SDK), channels, adapters, decorators,
            creational, behavioral, facade
tests/      14 unit-тестов
main.py     демонстрация
```
