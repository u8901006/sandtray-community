                                                                                
export const LANGUAGES=[
 {code:'zh-Hant',label:'繁體中文',tag:'zh-TW'},
 {code:'en',label:'English',tag:'en-US'},
 {code:'ja',label:'日本語',tag:'ja-JP'},
 {code:'zh-Hans',label:'简体中文',tag:'zh-CN'},
 {code:'ko',label:'한국어',tag:'ko-KR'},
] as const;
export type Language=(typeof LANGUAGES)[number]['code'];
                                                                                                                                                    
export const LOAD_FAILED:Record<Exclude<Language,'zh-Hant'>,string>={
 en:'English did not load. Please choose it again, or reload the page.',
 ja:'日本語を読み込めませんでした。もう一度選ぶか、ページを再読み込みしてください。',
 'zh-Hans':'简体中文没有加载，请再选一次，或重新加载页面。',
 ko:'한국어를 불러오지 못했습니다. 다시 선택하거나 페이지를 새로 고침해 주세요.',
};
export const isLanguage=(value:unknown):value is Language=>LANGUAGES.some(language=>language.code===value);
                                                                                    
export function matchLanguage(tag:string):Language|undefined{
 const [primary,...rest]=tag.toLowerCase().split('-');
 if(primary==='zh')return rest.includes('hant')||!rest.some(part=>part==='hans'||part==='cn'||part==='sg'||part==='my')?'zh-Hant':'zh-Hans';
 return primary==='en'||primary==='ja'||primary==='ko'?primary:undefined;
}
                                                                                                                           
export function pickLanguage({search,stored,browser}:{search:string;stored:string|null;browser:readonly string[]}):Language{
 const asked=new URLSearchParams(search).get('lang');if(asked){if(isLanguage(asked))return asked;const near=matchLanguage(asked);if(near)return near;}
 if(isLanguage(stored))return stored;
 for(const tag of browser){const found=matchLanguage(tag);if(found)return found;}
 return browser.length?'en':'zh-Hant';
}
