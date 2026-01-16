import os
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv
import logging
from database import Database

load_dotenv()


# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class EducationalProgramBot:
    def __init__(self, db_path: str):
        """
        Initialize the bot with SQLite database containing educational programs

        Args:
            db_path: Path to SQLite database file
        """
        self.db = Database(db_path)
        logger.info("Educational Program Bot initialized with database")

    def search_programs(self, cipher_query: str):
        """
        Search for educational programs matching the cipher query

        Args:
            cipher_query (str): The cipher code to search for (e.g., "070107 3")

        Returns:
            tuple: (list of formatted program strings, cipher_name if found)
        """
        programs, cipher_name = self.db.search_programs_by_cipher(cipher_query)

        # Format programs as strings: "code - name"
        formatted_results = [f"{prog['code']} - {prog['name']}" for prog in programs]

        return formatted_results, cipher_name

    def get_stats(self):
        """Get database statistics"""
        return self.db.get_statistics()

# Initialize bot instance
bot_instance = None

async def start_command(message: Message) -> None:
    """Send a message when the command /start is issued."""
    welcome_message = """
🎓 Добро пожаловать в бот поиска образовательных программ!

Отправьте мне шифр специальности (например: "4S03220203"), и я найду все подходящие образовательные программы.

Команды:
/start - Показать это сообщение
/help - Помощь
/status - Проверить статус бота

Просто отправьте шифр специальности для поиска!
    """
    await message.answer(welcome_message)

async def help_command(message: Message) -> None:
    """Send a message when the command /help is issued."""
    help_text = """
📚 Как использовать данного бота:

1. Отправьте шифр специальности
2. Бот найдет все соответствующие образовательные программы
3. Бот сформулирует ответ для абитуриента и отправит его в следующем формате: Код программы - Название программы + Перечень документов

Примеры запросов:
• 070107 3
• 4S03220203
• 5AB02140101

❗ Убедитесь, что шифр написан правильно!
    """
    await message.answer(help_text)

async def status_command(message: Message) -> None:
    """Check bot status and data availability."""
    global bot_instance

    if bot_instance is None:
        status_text = "❌ Данные не загружены. Обратитесь к администратору."
    else:
        try:
            stats = bot_instance.get_stats()
            status_text = (
                f"✅ Бот работает нормально\n"
                f"📊 Статистика базы данных:\n"
                f"  • Образовательных программ: {stats['programs']}\n"
                f"  • Шифров специальностей: {stats['ciphers']}\n"
                f"  • Связей: {stats['mappings']}"
            )
        except Exception as e:
            status_text = f"❌ Ошибка при получении статистики: {e}"

    await message.answer(status_text)

async def search_cipher(message: Message) -> None:
    """Handle cipher search requests."""
    global bot_instance

    if bot_instance is None:
        await message.answer("❌ Бот не настроен. Обратитесь к администратору.")
        return

    cipher_query = message.text.strip()

    # Search for matching programs
    results, cipher_name = bot_instance.search_programs(cipher_query)

    if results:
        # Format header with cipher name if available
        if cipher_name:
            response = f"Найденные программы для шифра '{cipher_query}' ({cipher_name}):\n\n"
        else:
            response = f"Найденные программы для шифра '{cipher_query}':\n\n"

        # Format results in monospace for easy copying
        monospace_results = "\n".join(results)
        response += f"```\nВы можете поступить в наш университет по данным ГОП:\n{monospace_results}\n\nСписок необходимых документов:\n1. Диплом с приложением (оригинал + копия)\n2. Сертификат ЕНТ при сдаче.\n3. Копия удостоверения личности.\n4. Медицинская справка формы 075-у со снимком флюрографии.\n5. Медицинская справка формы 063 (паспорт здоровья).\n6. Фотография 3х4 в электронном формате.\n\nДля дополнительной информации: https://www.ektu.kz/admissiondetails.aspx?ttab=1```"

        # Add count information normally
        response += f"\n\nВсего найдено: {len(results)} программ(ы)"

    else:
        response = f"❌ Не найдено программ для шифра '{cipher_query}'\n\n"
        response += "Проверьте правильность написания шифра.\n\n Если данная ошибка повторяется, то у нас нет ГОП по данному шифру"

    await message.answer(response, parse_mode='Markdown')

async def main():
    """Start the bot."""
    global bot_instance

    # Configuration
    TOKEN = os.getenv("BOT_TOKEN")
    DB_PATH = "./educational_programs.db"

    # Initialize the educational program bot
    try:
        bot_instance = EducationalProgramBot(DB_PATH)
        stats = bot_instance.get_stats()
        logger.info(f"Educational program bot initialized successfully")
        logger.info(f"Database stats - Programs: {stats['programs']}, Ciphers: {stats['ciphers']}, Mappings: {stats['mappings']}")
    except Exception as e:
        logger.error(f"Failed to initialize bot: {e}")
        return

    # Initialize bot and dispatcher
    bot = Bot(token=TOKEN)
    dp = Dispatcher()

    # Register handlers
    dp.message.register(start_command, Command("start"))
    dp.message.register(help_command, Command("help"))
    dp.message.register(status_command, Command("status"))
    
    # Handle all text messages as cipher search queries (not commands)
    dp.message.register(search_cipher, lambda message: message.text and not message.text.startswith('/'))

    # Start bot
    logger.info("Starting bot...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == '__main__':
    asyncio.run(main())
