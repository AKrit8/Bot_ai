import logging
from typing import Optional

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, ContextTypes, filters

from config import get_settings
from services.hh_client import build_hh_client_from_env
from services.resume_parser import parse_resume_file, parse_resume_text, extract_skill_tokens, normalize_skills
from services.skills_analyzer import compute_skill_gaps
from services.recommender import recommend_learning_paths, build_study_plan


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ASK_QUERY, ASK_RESUME = range(2)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Привет! Я карьерный помощник. Напишите сферу/позицию, которую вы целите.\n"
        "Например: Data Analyst в финтехе, middle, удалёнка"
    )
    return ASK_QUERY


async def handle_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not text:
        await update.message.reply_text("Пожалуйста, отправьте текст запроса (сфера/позиция).")
        return ASK_QUERY

    context.user_data["job_query"] = text
    await update.message.reply_text(
        "Спасибо! Теперь отправьте ваше резюме: PDF/DOCX/TXT или просто текстовым сообщением."
    )
    return ASK_RESUME


async def _download_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[bytes]:
    if update.message.document:
        tg_file = await update.message.document.get_file()
        bio = await tg_file.download_as_bytearray()
        return bytes(bio)
    if update.message.photo:
        return None
    return None


async def handle_resume(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.chat.send_action(ChatAction.TYPING)
    job_query = context.user_data.get("job_query")

    resume_text: Optional[str] = None
    file_name: Optional[str] = None
    file_bytes = await _download_file(update, context)
    if file_bytes is not None:
        file_name = update.message.document.file_name if update.message.document else "resume.dat"
        resume_text = parse_resume_file(file_bytes, file_name)
    else:
        if update.message.text:
            resume_text = parse_resume_text(update.message.text)

    if not resume_text:
        await update.message.reply_text("Не удалось прочитать резюме. Пришлите PDF/DOCX/TXT или текст.")
        return ASK_RESUME

    resume_tokens = normalize_skills(extract_skill_tokens(resume_text))

    cfg = get_settings()
    hh = build_hh_client_from_env()
    try:
        market = hh.aggregate_market_skills(query=job_query, limit=cfg.n_vacancies)
    except Exception as e:
        logger.exception("HH aggregation failed: %s", e)
        market = {}

    report = compute_skill_gaps(resume_tokens, market, similarity_threshold=85)
    recs = recommend_learning_paths(report.missing_skills, top_k=12)
    plan = build_study_plan(report.missing_skills)

    top_market = sorted(market.items(), key=lambda kv: -kv[1])[:20]
    top_market_str = ", ".join([f"{s} ({c})" for s, c in top_market]) or "нет данных"

    matched_str = ", ".join([f"{r}↔{m}" for (r, m, _s) in report.matched_skills[:20]]) or "—"
    missing_str = ", ".join([f"{s}" for (s, _d) in report.missing_skills[:20]]) or "—"

    lines = []
    lines.append("🧭 Анализ для запроса: " + job_query)
    lines.append("")
    lines.append("🔥 Топ навыков на рынке (частота):")
    lines.append(top_market_str)
    lines.append("")
    lines.append("✅ Совпадения резюме с рынком:")
    lines.append(matched_str)
    lines.append("")
    lines.append("⚠️ Недостающие навыки:")
    lines.append(missing_str)

    if recs:
        lines.append("")
        lines.append("📚 Рекомендации по обучению:")
        for skill, links in list(recs.items())[:10]:
            if links:
                lines.append(f"• {skill}: " + "; ".join(links[:3]))
            else:
                lines.append(f"• {skill}: подберите релевантные курсы/книги")

    if plan:
        lines.append("")
        lines.append("🗓 Примерный учебный план:")
        for row in plan:
            lines.append("• " + row)

    await update.message.reply_text("\n".join(lines)[:3500])

    await update.message.reply_text(
        "Готово! Можете изменить запрос, отправив новый текст сферы/позиции, или /start для нового диалога."
    )

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("Диалог завершён. Наберите /start чтобы начать сначала.")
    return ConversationHandler.END


def build_app() -> Application:
    cfg = get_settings()
    if not cfg.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN отсутствует в окружении")

    app = Application.builder().token(cfg.telegram_bot_token).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_query)],
            ASK_RESUME: [
                MessageHandler(filters.Document.ALL, handle_resume),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_resume),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(conv)
    return app


def main() -> None:
    app = build_app()
    logger.info("Bot starting...")
    app.run_polling(close_loop=False)


if __name__ == "__main__":
    main()