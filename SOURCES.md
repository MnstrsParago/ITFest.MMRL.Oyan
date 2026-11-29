# Sources and tools / Источники и инструменты

Требование п. 7.3 положения секции: указаны все сторонние библиотеки, сервисы и инструменты генеративного ИИ.

## Инструменты генеративного ИИ, использованные при разработке

- **Claude Code** (Anthropic), модель Claude Opus 5.5: с его помощью написан код прототипа
  (по моему техническому заданию; я читал и проверял каждую часть).

## Языковые модели, которые использует сам прототип (во время работы)

- **Groq API**: модель `openai/gpt-oss-120b` (OpenAI open-weight). https://console.groq.com
- **Google Gemini API**: `gemini-3.8-flash`, `gemini-3.5-flash`, `gemini-2.5-flash`. https://ai.google.dev
- **DeepSeek API**: `deepseek-flash` (подключён, но выключен из-за нулевого баланса). https://api-docs.deepseek.com
- **Anthropic API**: `claude-haiku-5-5` (подключён, выключен; только как крайний резерв). https://docs.anthropic.com

## Библиотеки Python

| Библиотека | Версия | Лицензия | Для чего |
|---|---|---|---|
| [Streamlit](https://streamlit.io) | 1.67.0 | Apache 2.0 | интерфейс |
| [openai](https://github.com/openai/openai-python) | 3.60.0 | Apache 2.0 | клиент для Groq и DeepSeek (OpenAI-совместимый API) |
| [google-genai](https://github.com/googleapis/python-genai) | 3.6.1 | Apache 2.0 | клиент Gemini |
| [anthropic](https://github.com/anthropics/anthropic-sdk-python) | 2.14.0 | MIT | клиент Anthropic (резерв) |
| Python standard library (`json`, `re`, `tomllib`, `threading`, `concurrent.futures`) | 3.11 | PSF | разбор файлов, удаление личных данных, конфиг, фоновая подготовка вопросов, проверка моделей |

Тесты: `streamlit.testing` (AppTest, входит в Streamlit) для тестов интерфейса; остальные тесты на чистом Python.

## Методические основы

- Таксономия Блума (пересмотренная): Anderson, L. W., & Krathwohl, D. R. (2001).
  *A Taxonomy for Learning, Teaching, and Assessing.* Используется для порядка вопросов.

## Демонстрационные данные

- Демо проводится на моей собственной лабораторной работе (AML Lab 1) по датасету
  *House Prices: Advanced Regression Techniques* (Kaggle; De Cock, D. (2011). Ames, Iowa: Alternative to the Boston Housing Data).
  Сама лабораторная в репозиторий не входит.
