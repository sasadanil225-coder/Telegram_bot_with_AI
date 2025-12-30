import asyncio
import json
import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode
from typing import Optional

# Конфигурация API
OPENROUTER_API_KEY = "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"
TELEGRAM_BOT_TOKEN = "8464685162:AAEziN6ff-1u94AlFDuP1xo5UbNii1CffrI"

# Модель нейросети
AI_MODEL = "mistralai/devstral-2512:free"

def get_ai_response(user_message: str) -> str:
    """
    Получает ответ от нейросети OpenRouter
    """
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Подготовка сообщения для нейросети
    data = {
        "model": AI_MODEL,
        "messages": [
            {
                "role": "system", 
                "content": "Ты полезный AI-ассистент по имени Nexus. Отвечай вежливо и по делу. Твой ответ будет отображаться в Telegram с поддержкой HTML-разметки. Ты можешь использовать следующие теги: <b>жирный текст</b>, <i>курсив</i>, <code>моноширинный код</code>, <pre>блок кода</pre>, <u>подчеркнутый</u>, <s>зачеркнутый</s>, <a href='URL'>ссылка</a>."
            },
            {
                "role": "user", 
                "content": user_message
            }
        ],
        "stream": False  # Убираем стриминг для простоты
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        response.raise_for_status()
        
        # Парсим JSON ответ
        response_data = response.json()
        
        # Извлекаем ответ нейросети
        if (response_data.get("choices") and 
            len(response_data["choices"]) > 0 and
            response_data["choices"][0].get("message") and
            response_data["choices"][0]["message"].get("content")):
            
            return response_data["choices"][0]["message"]["content"]
        else:
            return "Извините, не удалось получить ответ от нейросети."
            
    except requests.exceptions.Timeout:
        return "Извините, время ожидания ответа истекло. Попробуйте позже."
    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса: {e}")
        return "Произошла ошибка при подключении к нейросети."
    except json.JSONDecodeError:
        return "Ошибка обработки ответа от сервера."
    except Exception as e:
        print(f"Неизвестная ошибка: {e}")
        return "Произошла неизвестная ошибка."

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    welcome_text = (
        "👋 <b>Здравствуйте! Я бот Nexus 🤖</b>\n\n"
        "Я могу помочь вам с помощью умной нейросети:\n"
        "• <b>Ответить на вопросы</b>\n"
        "• <i>Помочь с решением задач</i>\n"
        "• <u>Подготовить тексты</u>\n"
        "• <code>И многое другое!</code>\n\n"
        "📝 Просто напишите мне свой вопрос или используйте команды:\n"
        "/help - список всех команд\n"
        "/about - информация обо мне"
    )
    await update.message.reply_text(welcome_text, parse_mode=ParseMode.HTML)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = (
        "📋 <b>Доступные команды:</b>\n\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать это сообщение\n"
        "/about - Информация о боте\n\n"
        "💡 <b>Как использовать нейросети:</b>\n"
        "Просто напишите мне любой вопрос или задачу, "
        "и я постараюсь помочь!\n\n"
        "<i>Примеры запросов:</i>\n"
        "• <b>«Расскажи о космосе»</b>\n"
        "• <i>«Помоги решить уравнение»</i>\n"
        "• <u>«Напиши план для сочинения»</u>"
    )
    await update.message.reply_text(help_text, parse_mode=ParseMode.HTML)

async def about(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /about"""
    about_text = (
        "🤖 <b>О боте Nexus:</b>\n\n"
        "Я — интеллектуальный помощник, использующий современные "
        "нейросетевые технологии для решения различных задач.\n\n"
        "✨ <b>Что я могу:</b>\n"
        "• <b>Отвечать на вопросы</b>\n"
        "• <i>Помогать с учебой и работой</i>\n"
        "• <u>Генерировать тексты</u>\n"
        "• <code>Решать логические задачи</code>\n\n"
        "⚡ <b>Просто напишите мне — и я постараюсь помочь!</b>"
    )
    await update.message.reply_text(about_text, parse_mode=ParseMode.HTML)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений (запросов к нейросети)"""
    user_message = update.message.text
    
    # Игнорируем команды, начинающиеся с /
    if user_message.startswith('/'):
        return
    
    # Отправляем статус "печатает..."
    typing_message = await update.message.reply_text("🤔 <b>Думаю...</b>", parse_mode=ParseMode.HTML)
    
    try:
        # Получаем ответ от нейросети
        ai_response = get_ai_response(user_message)
        
        # Удаляем сообщение "Думаю..." и отправляем ответ
        await typing_message.delete()
        
        # Если ответ слишком длинный, разбиваем на части
        if len(ai_response) > 4000:
            for i in range(0, len(ai_response), 4000):
                chunk = ai_response[i:i + 4000]
                await update.message.reply_text(chunk, parse_mode=ParseMode.HTML)
                await asyncio.sleep(0.5)  # Небольшая задержка между сообщениями
        else:
            await update.message.reply_text(ai_response, parse_mode=ParseMode.HTML)
            
    except Exception as e:
        # В случае ошибки отправляем сообщение об ошибке
        await typing_message.delete()
        error_text = (
            "😔 <b>К сожалению, произошла ошибка при обработке запроса.</b>\n"
            "Пожалуйста, попробуйте еще раз или обратитесь позже."
        )
        await update.message.reply_text(error_text, parse_mode=ParseMode.HTML)
        print(f"Ошибка в handle_message: {e}")

async def query_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /query"""
    # Если после команды есть текст, используем его как запрос
    if context.args:
        user_query = ' '.join(context.args)
        # Создаем фиктивное сообщение и вызываем обработчик
        update.message.text = user_query
        await handle_message(update, context)
    else:
        # Если запроса нет, просим его ввести
        await update.message.reply_text(
            "✍️ <b>Пожалуйста, напишите ваш вопрос после команды /query</b>\n\n"
            "<i>Например:</i> <code>/query Как работает искусственный интеллект?</code>",
            parse_mode=ParseMode.HTML
        )

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    print(f"Ошибка при обработке сообщения: {context.error}")
    
    if update and update.message:
        await update.message.reply_text(
            "⚠️ <b>Произошла ошибка. Пожалуйста, попробуйте еще раз.</b>",
            parse_mode=ParseMode.HTML
        )

def main():
    """Основная функция запуска бота"""
    print("🚀 Запуск бота Nexus...")
    
    # Создаем приложение бота
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Добавляем обработчики команд
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("about", about))
    app.add_handler(CommandHandler("query", query_command))
    
    # Добавляем обработчик текстовых сообщений (для запросов к нейросети)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Добавляем обработчик ошибок
    app.add_error_handler(error_handler)
    
    print("✅ Бот запущен и готов к работе!")
    print("📱 Используйте Ctrl+C для остановки")
    
    # Запускаем бота
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()