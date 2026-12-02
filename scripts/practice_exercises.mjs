// Учебные условия и ожидаемые результаты; используются только при сборке и тестировании.
export const practiceExercises = [
  {
    "id": "real",
    "args": [
      100000,
      8,
      12
    ],
    "question": "Капитал 100 000 ₽ вырос на 8%, а цены — на 12%. Какова реальная доходность и сколько денег осталось в ценах начала периода?",
    "answers": [
      [
        "rate",
        "Реальная доходность",
        -3.57,
        "%"
      ],
      [
        "realValue",
        "Покупательная способность",
        96428.57,
        "₽"
      ]
    ],
    "explanation": "Делим коэффициент роста капитала 1,08 на коэффициент роста цен 1,12. Номинальный рост не означает роста покупательной способности.",
    "fields": [
      "capital",
      "nominal",
      "inflation"
    ]
  },
  {
    "id": "reserve",
    "args": [
      60000,
      45000,
      90000,
      120000
    ],
    "question": "Доход 60 000 ₽, обязательные расходы 45 000 ₽, резерв 90 000 ₽. Внеплановый расход 120 000 ₽. Каков дефицит и срок его покрытия вместе с восстановлением резерва?",
    "answers": [
      [
        "gap",
        "Дефицит",
        30000,
        "₽"
      ],
      [
        "recovery",
        "Покрытие дефицита и восстановление",
        8,
        "мес."
      ]
    ],
    "explanation": "Свободный остаток — 15 000 ₽ в месяц. Сначала покрываем дефицит 30 000 ₽, затем восстанавливаем 90 000 ₽; без процентов по долгу и новых расходов.",
    "fields": [
      "income",
      "expenses",
      "reserve",
      "shock"
    ]
  },
  {
    "id": "compound",
    "args": [
      100000,
      5000,
      0,
      12
    ],
    "question": "Начальная сумма 100 000 ₽, ежемесячный взнос 5 000 ₽, эффективная ставка 0%, срок 12 месяцев. Каков итог и сколько заработано процентов?",
    "answers": [
      [
        "balance",
        "Итог",
        160000,
        "₽"
      ],
      [
        "interest",
        "Проценты",
        0,
        "₽"
      ]
    ],
    "explanation": "При нулевой ставке итог равен начальной сумме плюс 12 взносов. Рост капитала здесь полностью обеспечен собственными средствами.",
    "fields": [
      "compound-initial",
      "compound-monthly",
      "compound-annual",
      "compound-months"
    ]
  },
  {
    "id": "deposit",
    "args": [
      100000,
      12,
      1
    ],
    "question": "Вклад 100 000 ₽, номинальная ставка 12% годовых, срок один условный месяц. Будет ли разница между простыми процентами и капитализацией?",
    "answers": [
      [
        "simple",
        "Простые проценты: итог",
        101000,
        "₽"
      ],
      [
        "capitalized",
        "Капитализация: итог",
        101000,
        "₽"
      ],
      [
        "extra",
        "Разница",
        0,
        "₽"
      ]
    ],
    "explanation": "За один месяц проценты начисляются на один и тот же начальный капитал. Преимущество капитализации появляется, когда начисленные проценты сами начинают приносить доход.",
    "fields": [
      "deposit-principal",
      "deposit-annual",
      "deposit-months"
    ]
  },
  {
    "id": "loan",
    "args": [
      120000,
      0,
      12
    ],
    "question": "Учебный кредит 120 000 ₽ на 12 месяцев, номинальная ставка 0%, комиссий нет. Каковы ежемесячный платёж и переплата?",
    "answers": [
      [
        "payment",
        "Ежемесячный платёж",
        10000,
        "₽"
      ],
      [
        "interest",
        "Переплата",
        0,
        "₽"
      ]
    ],
    "explanation": "При нулевой ставке делим сумму кредита на число платежей. В реальном договоре отдельно проверяют комиссии и полную стоимость кредита.",
    "fields": [
      "loan-principal",
      "loan-annual",
      "loan-months"
    ]
  },
  {
    "id": "goal",
    "args": [
      220000,
      100000,
      0,
      12
    ],
    "question": "Цель 220 000 ₽ через 12 месяцев, уже есть 100 000 ₽, эффективная ставка 0%. Какой ежемесячный взнос нужен?",
    "answers": [
      [
        "monthly",
        "Ежемесячный взнос",
        10000,
        "₽"
      ],
      [
        "balance",
        "Итог",
        220000,
        "₽"
      ]
    ],
    "explanation": "Осталось накопить 120 000 ₽. Делим на 12 месяцев; при отсутствии процентов весь прирост обеспечивают взносы.",
    "fields": [
      "goal-target",
      "goal-initial",
      "goal-annual",
      "goal-months"
    ]
  },
  {
    "id": "scenario",
    "args": [
      100000,
      12,
      5000,
      0,
      6000,
      0
    ],
    "question": "Начальный капитал 100 000 ₽, срок 12 месяцев. Вариант А — 5 000 ₽ в месяц, Б — 6 000 ₽. Обе эффективные ставки 0%. Какова разница итогов и откуда она?",
    "answers": [
      [
        "a.balance",
        "Итог А",
        160000,
        "₽"
      ],
      [
        "b.balance",
        "Итог Б",
        172000,
        "₽"
      ],
      [
        "delta.balance",
        "Разница Б − А",
        12000,
        "₽"
      ]
    ],
    "explanation": "Вариант Б даёт на 1 000 ₽ больше собственных взносов в месяц. За 12 месяцев это 12 000 ₽; проценты в обоих вариантах равны нулю.",
    "fields": [
      "scenario-initial",
      "scenario-months",
      "scenario-monthly-a",
      "scenario-annual-a",
      "scenario-monthly-b",
      "scenario-annual-b"
    ]
  }
];

function escapeExercise(value){return String(value).replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));}
function formatExerciseNumber(value){const [whole,fraction]=String(value).split('.');return whole.replace(/\B(?=(\d{3})+(?!\d))/g,' ')+(fraction?','+fraction:'');}
export function renderExerciseLoad(exercise){const values=exercise.fields.map((id,i)=>[id,exercise.args[i]]);return '<div class="exercise-load" hidden><button type="button" class="button secondary" data-exercise-values="'+escapeExercise(JSON.stringify(values))+'">Подставить условия</button><p>Заменит ввод только в этом калькуляторе. «Вернуть пример» восстановит исходные числа.</p></div>';}
// A single inert form template keeps all native controls and avoids seven copies.
export function renderExerciseTemplate(){return '<template id="matrix-attempt-template"><form><p>Укажите числа с точностью до двух знаков после запятой.</p><div class="fields"><label><input type="number" step="0.01" min="-1000000000" max="1000000000" required autocomplete="off"></label></div><div class="calc-actions"><button type="submit" class="button secondary">Проверить решение</button><button type="reset" class="button secondary">Очистить ответ</button></div><p class="exercise-status" role="status" data-state="ready"></p></form></template>';}
export function renderExerciseAttempt(exercise){
 const answers=exercise.answers.map(([,label,value,unit])=>[label+', '+unit,value]);
 return '<details class="exercise-attempt" hidden data-answers="'+escapeExercise(JSON.stringify(answers))+'"><summary>Ввести свой ответ</summary></details>';
}
export function renderPracticeExercise(exercise){return '<div class="practice-exercise" data-exercise="'+escapeExercise(exercise.id)+'"><p class="micro">MATRIX / САМОПРОВЕРКА</p><p>'+escapeExercise(exercise.question)+'</p>'+renderExerciseLoad(exercise)+renderExerciseAttempt(exercise)+'<details class="exercise-solution"><summary>Показать ответ и объяснение</summary><ul>'+exercise.answers.map(([,label,value,unit])=>'<li>'+escapeExercise(label)+': <strong>'+escapeExercise(formatExerciseNumber(value)+' '+unit)+'</strong></li>').join('')+'</ul><p>'+escapeExercise(exercise.explanation)+'</p></details></div>';}
