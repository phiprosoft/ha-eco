// The parts of Home Assistant's frontend objects the card uses.

export interface HassEntityState {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

/** A part of a formatted state: the number, the unit, or what stands between. */
export interface ValuePart {
  type: "value" | "literal" | "unit";
  value: string;
}

export interface HassEntityRegistryEntry {
  entity_id: string;
  device_id?: string | null;
  platform: string;
  translation_key?: string | null;
}

export interface HomeAssistant {
  states: Record<string, HassEntityState>;
  entities: Record<string, HassEntityRegistryEntry>;
  locale: { language: string; number_format?: string; time_format?: string };
  language?: string;
  themes?: unknown;
  selectedTheme?: unknown;
  config: { currency: string; state?: string };
  /** The websocket connection; the energy date selection keeps its period here. */
  connection?: object;
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  /** A state as Home Assistant shows it: translated, with the entity's precision and unit. */
  formatEntityStateToParts?(stateObj: HassEntityState): ValuePart[];
  formatEntityState?(stateObj: HassEntityState): string;
  /** An entity's name as Home Assistant shows it. */
  formatEntityName?(stateObj: HassEntityState): string;
}

/** Rows of `recorder/statistics_during_period`, by statistic id. */
export type StatisticsResult = Record<
  string,
  | Array<{ start: number | string; change?: number | null; mean?: number | null }>
  | undefined
>;

export type Category = "pv" | "heat_pump" | "wallbox";

export interface BalanceFigures {
  /** Savings minus investments; null while it cannot be said. */
  balance: number | null;
  saved: number;
  invested: number;
  /** All yearly savings; null until every category has one. */
  perYear: number | null;
  /** All estimated yearly savings; null until every category has one. */
  projectedPerYear: number | null;
  /** The share of all investments the savings have covered, in percent;
   * null without an investment. */
  payback: number | null;
  /** The years until the savings cover all investments; null once they do,
   * or before there are yearly savings. */
  yearsLeft: number | null;
  /** How far the past is computed, in percent; null once it is. */
  progress: number | null;
  entityId: string;
}

/** A former heating, as the integration names it. */
export type Heating = "gas" | "oil" | "lpg" | "pellets" | "district_heating" | "electric";

export interface CategoryFigures {
  category: Category;
  /** The statistic that holds the saving per hour, kept by the integration. */
  savingStatistic: string;
  calculating: boolean;
  saving: number | null;
  investment: number | null;
  /** Saving minus investment; null while the saving is not known. */
  balance: number | null;
  perYear: number | null;
  projectedPerYear: number | null;
  countingSince: Date | null;
  entityId: string;
  heating: Heating | null;
  /** The PV plant's battery, whose saving is part of the plant's. */
  battery: BatteryFigures | null;
}

/** The battery's part of the PV plant, as the integration computed it. */
export interface BatteryFigures {
  saving: number;
  investment: number | null;
  perYear: number | null;
  payback: number | null;
  yearsLeft: number | null;
}

/** One area of `electricity_lens/figures`: where each of its figures is kept. */
export interface FigureArea {
  id: string;
  kind: "household" | "grid" | "solar" | "category" | "device" | "other";
  name: string;
  /** Statistics whose changes add up, by figure key such as "energy". */
  statistics: Record<string, string[] | undefined>;
  /** Whether the energy dashboard has a solar forecast. */
  forecast?: boolean;
  /** Whether its category has an investment. */
  investment?: boolean;
  /** For devices: whether it is not part of another device. */
  top_level?: boolean;
  /** For devices and categories: the energy dashboard's sensors of their power right now. */
  power?: string[];
}

export interface FiguresInfo {
  calculating: boolean;
  /** How far the past is computed, in percent; null once it is. */
  progress?: number | null;
  /** The levels the grid price has had, each with the start of its last
   * hour in seconds; null for a level it never had. */
  levels: { cheap: number | null; expensive: number | null };
  areas: FigureArea[];
  /** The energy dashboard's power sensors of the sources: the grid's are
   * positive while importing, the batteries' while discharging. */
  power?: { grid: string[]; solar: string[]; battery: string[] };
}

/** Rows of `recorder/statistics_during_period` with all types. */
export type StatisticsRows = Record<
  string,
  | Array<{
      start: number | string;
      change?: number | null;
      mean?: number | null;
      min?: number | null;
      max?: number | null;
    }>
  | undefined
>;

/** An entry of `recorder/get_statistics_metadata`. */
export interface StatisticMetadata {
  statistic_id: string;
  name?: string | null;
  has_sum?: boolean;
  /** 0 without a mean, 1 arithmetic, 2 circular, as for wind directions. */
  mean_type?: number;
  /** Before Home Assistant 2025.4; replaced by mean_type. */
  has_mean?: boolean;
  statistics_unit_of_measurement?: string | null;
  unit_class?: string | null;
}
