import logging
import re
import urllib.request
import csv
import io

from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler,
)

# ========== الإعدادات ==========
BOT_TOKEN = "8540173182:AAGOPlDQZuG65guf5lRFXxS3htuvziWorHg"
SHEET_ID = "1xjceFWpHqbVpJLY8IeO300c-pL9YpNrbbd9dtMXKKs4"

# روابط الورقتين CSV
URL_THANAWIA = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet=ثانوية"
URL_ASASI    = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/gviz/tq?tqx=out:csv&sheet=ثانية"

# حالات المحادثة
CHOOSE_LEVEL, ENTER_NAME = range(2)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ========== قراءة بيانات الشيت ==========
def fetch_students(url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        content = resp.read().decode("utf-8")
    reader = csv.DictReader(io.StringIO(content))
    students = []
    for row in reader:
        students.append({k.strip(): v.strip() for k, v in row.items()})
    return students


def search_student(name: str, level: str) -> dict | None:
    url = URL_THANAWIA if level == "ثانوية" else URL_ASASI
    try:
        students = fetch_students(url)
    except Exception as e:
        logger.error(f"خطأ في قراءة الشيت: {e}")
        return None

    name_clean = re.sub(r"\s+", " ", name.strip())

    for s in students:
        # جرب أعمدة محتملة للاسم
        student_name = (
            s.get("اسم الطالب") or
            s.get("الاسم") or
            s.get("C") or ""
        ).strip()
        student_name = re.sub(r"\s+", " ", student_name)

        if student_name and student_name == name_clean:
            return {
                "قاعة":  s.get("رقم القاعة") or s.get("A") or "—",
                "مقعد":  s.get("رقم المقعد") or s.get("B") or "—",
            }
    return None


# ========== handlers ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    keyboard = [["ثانوية", "أساسي"]]
    await update.message.reply_text(
        "مرحباً 👋\nاختر الحلقة الدراسية:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return CHOOSE_LEVEL


async def choose_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    level = update.message.text.strip()
    if level not in ["ثانوية", "أساسي"]:
        await update.message.reply_text("الرجاء اختيار ثانوية أو أساسي من الأزرار.")
        return CHOOSE_LEVEL

    # احفظ الحلقة المختارة — "أساسي" بالشيت اسمها "ثانية"
    context.user_data["level"] = "ثانوية" if level == "ثانوية" else "ثانية"

    await update.message.reply_text(
        "أدخل الاسم الثلاثي للطالب:",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ENTER_NAME


async def enter_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    name  = update.message.text.strip()
    level = context.user_data.get("level", "ثانوية")

    result = search_student(name, level)

    if result:
        await update.message.reply_text(
            f"مع تمنياتنا بالتوفيق والنجاح 🌟\n"
            f"القاعة: {result['قاعة']}\n"
            f"رقم الجلوس: {result['مقعد']}"
        )
    else:
        await update.message.reply_text(
            "⚠️ لم يتم العثور على الاسم.\n"
            "تأكد من كتابة الاسم الثلاثي كاملاً كما هو مسجل.\n\n"
            "للمحاولة مجدداً أرسل /start"
        )

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("تم الإلغاء. أرسل /start للبدء من جديد.")
    return ConversationHandler.END


# ========== تشغيل البوت ==========
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start),
                      MessageHandler(filters.Regex(r"^ابدأ$"), start)],
        states={
            CHOOSE_LEVEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, choose_level)],
            ENTER_NAME:   [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv)
    logger.info("البوت شغّال ✅")
    app.run_polling()


if __name__ == "__main__":
    main()
