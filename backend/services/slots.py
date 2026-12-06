"""5.1. Inspect explicit intake facts before the spec builder supplies defaults."""
import re

from backend.rules.dependencies import with_dependencies

# Ordered by impact on scope and cost. Unanswered items stay visible at generation.
QUESTIONS = {
    'purpose': 'What business goal should the app serve?',
    'features': 'What are the main things a customer should be able to do?',
    'budget': 'What is the maximum budget in SAR?',
    'platforms': 'Which platforms do you need: iOS, Android or web?',
    'delivery': 'Who handles delivery: your drivers or a delivery partner?',
    'booking': 'Which staff or schedules should customers book?',
    'payments': 'Will customers pay in the app?',
    'payment_methods': 'Which payment methods do you need?',
    'login': 'How should customers sign in, or can they use the app as guests?',
    'deadline': 'When should the app be ready?',
    'users': 'Who will use the app?',
    'languages': 'Which languages should the prototype support?',
}
AR = {
    'purpose': 'ما الهدف من التطبيق؟', 'features': 'وش أهم الأشياء اللي يحتاج العميل يسويها؟',
    'budget': 'كم الحد الأعلى للميزانية بالريال؟', 'platforms': 'تحتاج آيفون أو أندرويد أو ويب؟',
    'delivery': 'التوصيل بسائقين عندكم أو عن طريق شريك؟', 'booking': 'مين الموظفين أو وش المواعيد المتاحة للحجز؟',
    'payments': 'هل يحتاج العميل يدفع داخل التطبيق؟', 'payment_methods': 'وش طرق الدفع المطلوبة؟',
    'login': 'كيف يسجل العميل دخوله، أو تفضل استخدام التطبيق كضيف؟', 'deadline': 'متى تحتاج التطبيق يكون جاهز؟',
    'users': 'مين بيستخدم التطبيق؟', 'languages': 'وش اللغات المطلوبة؟',
}
UNCERTAIN = re.compile(r"\b(i (?:do not|don['’]t) know|not sure what i want)\b|ما (?:أدري|ادري|أعرف|اعرف)(?: وش)?", re.I)
METHODS = {'mada_payment', 'apple_pay', 'stc_pay', 'cash_payment'}


def check_slots(spec: dict, round_number: int, *, catalog=(), text='', asked=(), discovery_started=False) -> dict:
    """round_number is the number of clarification rounds already sent."""
    meta = spec.get('meta', spec)
    constraints = spec.get('constraints', spec)
    requested = {f.get('catalog_id') or f.get('phrase') or f.get('title') for f in spec.get('features', [])
                 if f.get('source', 'client') == 'client' and f.get('status') != 'excluded'}
    requested.discard(None)
    known_ids = requested & {r['id'] for r in catalog}
    ids = requested | set(with_dependencies(sorted(known_ids), catalog))
    decisions = spec.get('intake_answers') or {}
    payments = decisions.get('payments')
    present = {
        'purpose': meta.get('purpose'), 'users': meta.get('users'), 'features': requested,
        'budget': constraints.get('budget_sar_max') is not None, 'platforms': meta.get('platforms'),
        'languages': meta.get('languages'), 'deadline': constraints.get('deadline_weeks'),
        'login': ids & {'phone_otp_login', 'email_login'} or decisions.get('login'),
        'payments': ids & METHODS or payments,
        'payment_methods': payments != 'in_app' or ids & METHODS or decisions.get('payment_methods'),
        'delivery': 'checkout_delivery' not in ids or decisions.get('delivery'),
        'booking': 'booking_calendar' not in ids or decisions.get('booking'),
    }
    missing = [key for key in QUESTIONS if not present[key]]
    discovery = discovery_started or len(requested) < 3 or bool(UNCERTAIN.search(text))
    ar = bool(re.search(r'[\u0600-\u06ff]', text))
    prompts = AR if ar else QUESTIONS
    keys = [key for key in missing if key not in asked][:3]
    questions = [prompts[key] for key in keys]
    if discovery and round_number == 0:
        keys = ['discovery']
        questions = ['وش تبيع ومين عملاؤك؟ وش أكثر خطوة تأخذ وقتكم اليوم؟' if ar
                     else 'What do you sell and who buys it? Which part of serving them takes the most time?']
    if round_number >= (1 if discovery else 2):
        keys, questions = [], []
    assumptions = [f'{key.replace("_", " ").capitalize()} unconfirmed; pending client clarification.'
                   for key in missing] if not questions else []
    return dict(missing=missing, questions=questions, question_keys=keys, discovery=discovery, assumptions=assumptions)
