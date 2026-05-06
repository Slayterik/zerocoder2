# -*- coding: utf-8 -*-
"""
Сайт-генератор постов для товара на Flask + AI (DeepSeek).
Посты генерируются языковой моделью через API routerai.ru.
Запуск: python app.py
"""

# ============================================================
# ИМПОРТЫ
# ============================================================
import requests
from flask import Flask, render_template, request, jsonify

# ============================================================
# СОЗДАЁМ ПРИЛОЖЕНИЕ
# ============================================================
app = Flask(__name__)

# ============================================================
# НАСТРОЙКИ API
# Замените ключ и URL, если используете другой провайдер.
# ============================================================

# API-ключ от routerai.ru
API_KEY = "sk-jSeDFhl1HX0OQSE6Erj9m4byn6UgR6x6"

# Базовый URL API (совместим с форматом OpenAI)
API_URL = "https://routerai.ru/api/v1/chat/completions"

# Модель для генерации (можно сменить на другую из routerai.ru)
API_MODEL = "deepseek/deepseek-v4-pro"

# ============================================================
# НАСТРОЙКИ ИЗ voice.md
# Эти переменные можно менять, чтобы контролировать стиль поста.
# Они также дублируются в файле voice.md для справки.
# ============================================================

# Общий тон: "дружелюбный", "профессиональный", "энергичный", "спокойный"
VOICE_TONE = "дружелюбный"

# Длина поста: "короткий", "средний", "длинный"
VOICE_LENGTH = "средний"

# Количество эмодзи: "нет", "мало", "умеренно", "много"
VOICE_EMOJI = "умеренно"

# Стиль заголовка: "капсом", "восклицание", "вопрос", "обычный"
VOICE_HEADER = "восклицание"

# ============================================================
# НАСТРОЙКИ НАСТРОЕНИЙ (MOOD)
# Описание эмоциональной окраски для каждого значения селекта.
# Модель получит эти инструкции и подстроит стиль текста.
# Можно добавлять новые или менять формулировки.
# ============================================================
MOOD_INSTRUCTIONS = {
    "радостное": (
        "напиши в радостном и воодушевляющем тоне, "
        "используй восторженные фразы, добавь энтузиазм"
    ),
    "профессиональное": (
        "напиши в профессиональном и экспертном тоне, "
        "подчеркни компетентность и надёжность"
    ),
    "успокаивающее": (
        "напиши в мягком успокаивающем тоне, "
        "создай атмосферу уюта и доверия"
    ),
    "энергичное": (
        "напиши в максимально энергичном и динамичном тоне, "
        "используй сильные призывы к действию, добавь драйв"
    ),
}

# ============================================================
# ОПИСАНИЕ ДЛИНЫ ПОСТА (передаётся модели)
# Сколько примерно предложений ожидаем в тексте.
# ============================================================
LENGTH_INSTRUCTIONS = {
    "короткий": "2–3 предложения",
    "средний": "4–6 предложений",
    "длинный": "7–10 предложений",
}

# ============================================================
# ОПИСАНИЕ КОЛИЧЕСТВА ЭМОДЗИ (передаётся модели)
# ============================================================
EMOJI_INSTRUCTIONS = {
    "нет": "не используй эмодзи вообще",
    "мало": "добавь 1–2 эмодзи",
    "умеренно": "добавь 3–4 эмодзи",
    "много": "добавь 5–7 эмодзи, сделай текст ярким",
}


def build_system_prompt():
    """
    Формируем системный промпт для модели.
    Он задаёт общие правила генерации поста.
    Меняйте текст ниже, чтобы менять поведение модели.
    """
    length = LENGTH_INSTRUCTIONS.get(VOICE_LENGTH, "4–6 предложений")
    emoji = EMOJI_INSTRUCTIONS.get(VOICE_EMOJI, "добавь 3–4 эмодзи")

    prompt = (
        "Ты — опытный копирайтер для соцсетей и маркетплейсов. "
        "Твоя задача — написать продающий пост о товаре.\n\n"
        f"Общий тон поста: {VOICE_TONE}.\n"
        f"Длина поста: {length}.\n"
        f"{emoji}.\n"
        "Пост должен быть уникальным, цепляющим, с призывом к действию в конце.\n"
        "Не пиши заголовки в кавычках — сразу текст.\n"
        "Не упоминай, что ты нейросеть или ИИ."
    )
    return prompt


def build_user_prompt(product_url, product_name, price_benefit, mood):
    """
    Формируем пользовательский промпт с данными из формы.
    product_url    — ссылка на товар (обязательное поле)
    product_name   — название товара (опционально)
    price_benefit  — цена или выгода (опционально)
    mood           — выбранное настроение из селекта
    """
    mood_instruction = MOOD_INSTRUCTIONS.get(mood, MOOD_INSTRUCTIONS["радостное"])

    # Собираем контекст для модели
    parts = [f"Ссылка на товар: {product_url}"]

    if product_name:
        parts.append(f"Название товара: {product_name}")

    if price_benefit:
        parts.append(f"Цена / выгода: {price_benefit}")

    parts.append(f"Настроение поста: {mood_instruction}")

    user_text = "\n".join(parts)
    user_text += (
        "\n\nИспользуй информацию о товаре, чтобы написать убедительный пост. "
        "Пост должен выглядеть естественно и привлекательно."
    )

    return user_text


def call_ai(system_prompt, user_prompt):
    """
    Отправляем запрос к API routerai.ru.
    Возвращаем текст ответа от модели.
    """
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": API_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.9,
        "max_tokens": 1024,
    }

    response = requests.post(API_URL, headers=headers, json=payload, timeout=60)
    response.raise_for_status()

    data = response.json()
    return data["choices"][0]["message"]["content"].strip()


def format_header(text):
    """
    При необходимости форматирует заголовок первой строки поста.
    Меняем логику здесь, если нужен другой стиль заголовка.
    """
    lines = text.split("\n")
    first_line = lines[0]

    if VOICE_HEADER == "капсом":
        first_line = first_line.upper()
    elif VOICE_HEADER == "восклицание":
        if not first_line.endswith("!"):
            first_line = first_line.rstrip(".") + "!"
    elif VOICE_HEADER == "вопрос":
        if not first_line.endswith("?"):
            first_line = first_line.rstrip(".") + "?"

    lines[0] = first_line
    return "\n".join(lines)


# ============================================================
# МАРШРУТЫ
# ============================================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    # Получаем данные из формы
    product_url = request.form.get("product_url", "").strip()
    product_name = request.form.get("name", "").strip()
    price_benefit = request.form.get("price", "").strip()
    mood = request.form.get("mood", "радостное")

    # Проверяем, что ссылка заполнена (обязательное поле)
    if not product_url:
        return jsonify({"error": "Ссылка на товар обязательна"}), 400

    try:
        # Формируем промпты
        system_prompt = build_system_prompt()
        user_prompt = build_user_prompt(product_url, product_name, price_benefit, mood)

        # Вызываем AI-модель
        post_text = call_ai(system_prompt, user_prompt)

        # Применяем стиль заголовка
        post_text = format_header(post_text)

        return jsonify({"post": post_text})

    except requests.exceptions.Timeout:
        return jsonify({"error": "Сервер не ответил вовремя, попробуйте ещё раз"}), 504
    except requests.exceptions.HTTPError as e:
        return jsonify({"error": f"Ошибка API: {e.response.status_code}"}), 502
    except Exception as e:
        return jsonify({"error": f"Произошла ошибка: {str(e)}"}), 500


# ============================================================
# ЗАПУСК
# ============================================================
if __name__ == "__main__":
    app.run(debug=True, port=5000)
