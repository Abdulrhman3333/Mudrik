// M2 supports M1 (0.3): mirror of backend/schemas.py and contracts/app_spec.schema.json (frozen v1).
// Do not fork the schema: change backend/schemas.py by PR, then update this file.

export type Platform = 'ios' | 'android' | 'web';
export type AppCategory = 'ordering' | 'booking' | 'listings';

export const COMPONENT_TYPES = [
  'AppBar', 'BottomTabs', 'TabBar',
  'Banner', 'Text', 'Image', 'ProductGrid', 'ProductCard', 'ListItem', 'EmptyState',
  'PrimaryButton', 'TextField', 'OTPInput', 'SearchBar', 'Toggle', 'QuantityStepper',
  'CartSummary', 'PaymentSheet', 'OrderStatusTimeline',
] as const;
export type ComponentType = typeof COMPONENT_TYPES[number];

export type ScreenTemplate =
  | 'generic' | 'login' | 'otp' | 'catalog_home' | 'product_detail' | 'cart' | 'checkout'
  | 'order_status' | 'orders_list' | 'profile' | 'booking_calendar' | 'booking_confirmation'
  | 'listing_detail' | 'search_results';

export type MockActionName =
  | 'login' | 'verify_otp' | 'add_to_cart' | 'remove_from_cart' | 'checkout' | 'pay' | 'advance_order';

export interface Meta {
  name: string; category: AppCategory; purpose: string; users?: string[];
  platforms: Platform[]; languages?: ('ar' | 'en')[]; direction?: 'rtl' | 'ltr';
}
export interface Constraints { budget_sar_min?: number | null; budget_sar_max?: number | null; deadline_weeks?: number | null }
export interface Theme {
  mode?: 'light' | 'dark'; primary?: string; background?: string; radius?: number;
  font?: 'default' | 'rounded' | 'serif'; nav?: 'bottom_tabs' | 'top_tabs' | 'none'; density?: 'comfortable' | 'compact';
}
export interface Feature {
  id: string; catalog_id?: string | null; title?: string | null;
  priority?: 'must' | 'should' | 'could'; status?: 'included' | 'excluded' | 'needs_review';
  source?: 'client' | 'dependency' | 'suggested'; variant?: string | null; requires?: string[];
}
export type Action =
  | { type: 'navigate'; screen_id: string }
  | { type: 'back' }
  | { type: 'mock'; name: MockActionName; then_screen_id?: string | null };
export interface Component { id: string; type: ComponentType; props?: Record<string, unknown>; action?: Action | null }
export interface Screen { id: string; template?: ScreenTemplate; title?: string | null; feature_ids?: string[]; components?: Component[] }
export interface Navigation { initial_screen_id: string; tabs?: string[] }
export interface AppSpec {
  spec_version: number; meta: Meta; constraints?: Constraints; theme?: Theme;
  features: Feature[]; screens: Screen[]; navigation: Navigation;
  mock_data?: Record<string, string>; assumptions?: string[]; open_questions?: string[];
}

export interface CatalogRow {
  id: string; name: string; category: 'shared' | AppCategory; description?: string; platforms: Platform[];
  effort_hours_min: number; effort_hours_max: number; requires?: string[]; variant_group?: string | null;
  status: 'supported' | 'needs_provider_setup' | 'not_offered' | 'unknown'; notes?: string;
}

export interface Session { id: string; state: string; spec: AppSpec; mode: 'fixture' | 'live' }
export interface MessageResult extends Session { reply: string; route: string }
