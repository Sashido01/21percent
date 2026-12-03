export const VERSION = '0.0.100';
export const BASE = 'https://github.com/Sashido01/21percent/blob/main/';
export const researchPublications = [
  {
    "id": "ruble",
    "title": "Цифровой рубль",
    "description": "Единая живая карта: 11 веток, 30 визуальных схем, 51 вопрос. Полный текст и модели раскрываются на каждом этапе.",
    "date": "2026-11-28",
    "category": "Деньги и платежи",
    "page": "ruble/",
    "format": "interactive",
    "keywords": "цифровой рубль СБП пенсия зарплата комиссии кошелёк безопасность бизнес будущее блокчейн токены реестр архитектура",
    "questionAnchor": "#question-index",
    "sourceChecks": [
      {
        "source": "cbr",
        "status": "reviewed",
        "date": "2026-11-29",
        "query": "site:cbr.ru цифровой рубль вопросы ответы; гибридная архитектура блокчейн; доклад 2020; стандарты",
        "links": ["https://www.cbr.ru/faq/dr/","https://www.cbr.ru/press/event/?id=16893","https://www.cbr.ru/StaticHtml/File/112957/Consultation_Paper_201013.pdf","https://www.cbr.ru/PSystem/dr/doc_dr/standarts/"]
      },
      {
        "source": "habr",
        "status": "reviewed",
        "date": "2026-11-29",
        "query": "site:habr.com цифровой рубль архитектура токены блокчейн смарт-контракты",
        "links": ["https://habr.com/ru/companies/rshb/articles/1031170/comments/","https://habr.com/ru/articles/946840/comments/","https://habr.com/ru/articles/946840/","https://habr.com/ru/companies/rshb/articles/1066572/"]
      },
      {
        "source": "reddit",
        "status": "reviewed",
        "date": "2026-11-28",
        "query": "site:reddit.com цифровой рубль СБП наличные; digital euro CBDC cash privacy offline payments",
        "links": ["https://www.reddit.com/r/eupersonalfinance/comments/1qh4ifk/how_do_do_you_feel_about_the_digital_euro/","https://www.reddit.com/r/EU_Economics/comments/1qbertn/the_digital_euro_let_the_public_interest_prevail/"],
        "note": "Международные ветки проверены 28.11; 29.11 запрос site:reddit.com CBDC blockchain centralized ledger вернул дискуссию о необходимости блокчейна, но прямой доступ к новой ветке недоступен. Не используется как доказательство."
      }
    ]
  }
];
export function recentResearch(limit=3, publications=researchPublications){
 if(!Number.isSafeInteger(limit)||limit<0)throw new RangeError('Недопустимый размер списка исследований.');
 return [...publications].sort((a,b)=>b.date.localeCompare(a.date)||a.id.localeCompare(b.id)).slice(0,limit);
}
export const resources = [
 ...researchPublications.map(item=>({id:item.id,icon:'research',category:'research',title:item.title,description:item.description,keywords:item.keywords||'',path:'docs/'+item.page+'index.html',page:item.page,questions:item.questionAnchor?item.page+item.questionAnchor:undefined})),
 {id:'verify',icon:'research',category:'research',title:'Как проверить финансовую новость',description:'Первоисточники, даты, определения, расчёты и ограничения.',path:'research/METHOD.md'},
 {id:'template',icon:'library',category:'research',title:'Шаблон исследования',description:'От проверяемого утверждения до фактов, гипотез и вывода.',path:'research/TEMPLATE.md'},
 {id:'real',calculatorLabel:'Реальная доходность',icon:'real',category:'practice',title:'Что осталось после инфляции?',description:'Номинальная и реальная доходность, покупательная способность.',path:'practice/01-real-return.md'},
 {id:'reserve',calculatorLabel:'Финансовый резерв',icon:'reserve',category:'practice',title:'Резерв и непредвиденный расход',description:'Ликвидность, обязательные расходы и финансовая устойчивость.',path:'practice/02-reserve.md'},
 {id:'compound',calculatorLabel:'Накопления',icon:'compound',category:'practice',title:'Как растут накопления?',description:'Сложный процент, ежемесячные взносы и рост капитала.',keywords:'накопления капитализация проценты пополнение',path:'practice/03-compound-interest.md'},
 {id:'deposit',calculatorLabel:'Вклады',icon:'compound',category:'practice',title:'Вклад: простые проценты или капитализация?',description:'Сравнение двух способов начисления процентов при одинаковой номинальной ставке.',keywords:'вклад депозиты простые проценты капитализация',path:'practice/04-deposit.md'},
 {id:'loan',calculatorLabel:'Кредиты',icon:'practice',category:'practice',title:'Сколько стоит кредит?',description:'Ежемесячный аннуитетный платёж, общая сумма выплат и переплата.',keywords:'кредит аннуитет заём проценты переплата',path:'practice/05-loan.md'},
 {id:'goal',calculatorLabel:'Финансовая цель',icon:'compound',category:'practice',title:'Как накопить на финансовую цель?',description:'Необходимый ежемесячный взнос с процентами и без них.',keywords:'финансовая цель ежемесячный взнос накопить план',path:'practice/06-financial-goal.md'},
 {id:'scenario',calculatorLabel:'Сравнение сценариев',icon:'compound',category:'practice',title:'Что важнее: ставка или взнос?',description:'Два сценария накоплений: собственные средства, проценты и итоговая разница.',keywords:'сравнение сценариев накоплений ставки взносы стратегия',path:'practice/07-savings-scenarios.md'},
 {id:'event',icon:'community',category:'community',title:'Подготовить встречу',description:'Сценарий, цели, фактические результаты и следующий шаг.',path:'events/TEMPLATE.md'},
 {id:'contribute',icon:'community',category:'community',title:'Как внести вклад',description:'Предложить идею, исследование, учебный кейс или проект.',path:'CONTRIBUTING.md'}
];
export function calculatorHref(item){return item.category==='practice'&&item.calculatorLabel?'#'+item.id+'-title':null;}
export const practiceCalculators=resources.filter(item=>calculatorHref(item));
export function calculatorCountLabel(count){
 const plural=new Intl.PluralRules('ru-RU').select(count);
 return count+' '+(plural==='one'?'калькулятор':plural==='few'?'калькулятора':'калькуляторов');
}
export const projects = [
 {id:'invest',icon:'invest',title:'21% INVEST',status:'Практика обсуждений',description:'Личный инвестиционный эксперимент организатора. Не общий счёт и не управление чужими средствами.',path:'projects/INVEST.md'},
 {id:'finplay',icon:'finplay',title:'FinPlay',status:'Разработка / прототип',description:'Многопользовательский игровой образовательный формат.',path:'projects/README.md'},
 {id:'cash404',icon:'cash404',title:'CASH404',status:'Разработка',description:'Интерактивный финансовый детектив.',path:'projects/README.md'},
 {id:'auction',icon:'auction',title:'Аукцион знаний',status:'Идея',description:'Игровой обмен знаниями и обсуждение финансовых вопросов.',path:'projects/README.md'},
 {id:'moneyhub',icon:'moneyhub',title:'MoneyHub',status:'Идея',description:'Направление совместного финансового технологического проекта.',path:'projects/README.md'},
 {id:'tax',icon:'tax',title:'Налоговый калькулятор',status:'Идея',description:'Инструмент учебных расчётов с проверяемыми правилами.',path:'projects/README.md'}
];
export const categoryNames = {research:'Исследования',practice:'Практика',community:'Сообщество'};
export function selectResources(query='',category='all'){
 const words=query.trim().toLocaleLowerCase('ru-RU').split(/\s+/).filter(Boolean);
 return resources.filter(item=>(category==='all'||item.category===category)&&words.every(word=>[item.title,item.description,item.keywords||"",categoryNames[item.category]].join(' ').toLocaleLowerCase('ru-RU').includes(word)));
}
