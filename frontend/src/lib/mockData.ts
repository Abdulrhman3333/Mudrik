// 3.5: mock data packs per app category. Hand-written placeholders for the prototype only:
// every item is simulated, prices are illustrative, no real brands, people or addresses.
import type {AppCategory} from './contracts';

export interface MockItem {
  id: string;
  name: string;        // Arabic
  name_en: string;
  description: string;
  price_sar: number;
}

export interface MockPack {
  id: string;
  category: AppCategory;
  simulated: true;
  items: MockItem[];
}

export const PACKS: Record<string, MockPack> = {
  coffee_menu_v1: {
    id: 'coffee_menu_v1', category: 'ordering', simulated: true,
    items: [
      {id: 'latte', name: 'لاتيه', name_en: 'Latte', description: 'إسبريسو مع حليب مبخر', price_sar: 16},
      {id: 'cappuccino', name: 'كابتشينو', name_en: 'Cappuccino', description: 'إسبريسو وحليب ورغوة', price_sar: 15},
      {id: 'americano', name: 'أمريكانو', name_en: 'Americano', description: 'إسبريسو مع ماء ساخن', price_sar: 12},
      {id: 'spanish_latte', name: 'سبانش لاتيه', name_en: 'Spanish latte', description: 'لاتيه بالحليب المكثف', price_sar: 18},
      {id: 'cold_brew', name: 'كولد برو', name_en: 'Cold brew', description: 'قهوة منقوعة على البارد', price_sar: 17},
      {id: 'croissant', name: 'كرواسون', name_en: 'Croissant', description: 'كرواسون بالزبدة', price_sar: 9},
    ],
  },
  salon_services_v1: {
    id: 'salon_services_v1', category: 'booking', simulated: true,
    items: [
      {id: 'haircut', name: 'قص شعر', name_en: 'Haircut', description: '30 دقيقة', price_sar: 60},
      {id: 'beard', name: 'تهذيب لحية', name_en: 'Beard trim', description: '20 دقيقة', price_sar: 40},
      {id: 'facial', name: 'تنظيف بشرة', name_en: 'Facial', description: '45 دقيقة', price_sar: 120},
      {id: 'massage', name: 'مساج', name_en: 'Massage', description: '60 دقيقة', price_sar: 200},
    ],
  },
  apartments_v1: {
    id: 'apartments_v1', category: 'listings', simulated: true,
    items: [
      {id: 'apt_2br', name: 'شقة غرفتين', name_en: '2-bedroom apartment', description: 'حي تجريبي أ · 95 م²', price_sar: 3500},
      {id: 'apt_3br', name: 'شقة 3 غرف', name_en: '3-bedroom apartment', description: 'حي تجريبي ب · 140 م²', price_sar: 5200},
      {id: 'studio', name: 'استوديو', name_en: 'Studio', description: 'حي تجريبي ج · 45 م²', price_sar: 2200},
      {id: 'villa', name: 'فيلا', name_en: 'Villa', description: 'حي تجريبي د · 320 م²', price_sar: 11000},
    ],
  },
};

const DEFAULT_PACK: Record<AppCategory, string> = {
  ordering: 'coffee_menu_v1', booking: 'salon_services_v1', listings: 'apartments_v1',
};

/** Resolve a component's `data` prop through spec.mock_data, falling back to the category pack. */
export function resolvePack(dataKey: string | undefined, mockData: Record<string, string> | undefined,
                            category: AppCategory): MockPack {
  const key = (dataKey ?? '').replace(/^mock\./, '');
  const packId = (key && mockData?.[key]) || DEFAULT_PACK[category];
  return PACKS[packId.replace(/^packs\//, '')] ?? PACKS[DEFAULT_PACK[category]];
}
