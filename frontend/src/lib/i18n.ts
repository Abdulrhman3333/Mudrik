// 3.2/3.5: Arabic/English strings owned by the renderer and the simulated runtime.
// Text that comes from the spec (labels, titles, option names) is shown as written: the App Spec
// stores one string per prop, so the toggle cannot translate it without a schema change.
export type Lang = 'ar' | 'en';

export const UI = {
  ar: {
    banner: 'نموذج تجريبي. الأزرار والبيانات محاكاة.', toLang: 'English', back: 'رجوع',
    image: 'صورة تجريبية', item: 'عنصر تجريبي', search: 'بحث', empty: 'لا يوجد شيء هنا',
    cartEmpty: 'السلة فارغة', total: 'الإجمالي', payTitle: 'الدفع — تجريبي فقط', amount: 'المبلغ',
    payNote: 'لا يتم جمع أي بيانات دفع حقيقية. الدفع ينجح دائماً في النموذج.', demoOrder: 'طلب تجريبي',
    demo: 'تجريبي', map: 'خريطة ثابتة (محاكاة)', steps: ['استلمنا طلبك', 'يتم التحضير', 'جاهز'],
  },
  en: {
    banner: 'Prototype. Buttons and data are simulated.', toLang: 'العربية', back: 'Back',
    image: 'Sample image', item: 'Sample item', search: 'Search', empty: 'Nothing here yet',
    cartEmpty: 'Your cart is empty', total: 'Total', payTitle: 'Payment (demo only)', amount: 'Amount',
    payNote: 'No real payment details are collected. Payment always succeeds in the prototype.', demoOrder: 'Demo order',
    demo: 'demo', map: 'Static map (simulated)', steps: ['Order received', 'Preparing', 'Ready'],
  },
} as const;

export const sar = (n: number, lang: Lang): string => (lang === 'en' ? `SAR ${n}` : `${n} ريال`);

/** Mock pack items carry both names; spec-provided names have only one. */
export const localName = (item: {name: string; name_en?: string}, lang: Lang): string =>
  lang === 'en' && item.name_en ? item.name_en : item.name;
