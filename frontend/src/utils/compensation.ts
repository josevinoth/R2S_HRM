export interface CompBreakupFields {
  ctc_annual: string;
  basic_monthly: string;
  hra_monthly: string;
  conveyance_monthly: string;
  special_allowance_monthly: string;
  other_allowances_monthly: string;
}

/**
 * Splits Annual CTC into standard monthly Indian salary components:
 * 50% Basic, 20% HRA, Rs. 1,600 Conveyance (when monthly fixed >= 20,000),
 * and remaining balance into Special Allowance.
 */
export function splitAnnualCtcMonthly(ctcAnnualStr: string): CompBreakupFields {
  const ctc = Math.max(0, Number(ctcAnnualStr) || 0);
  const monthlyFixed = ctc / 12;
  const basic = monthlyFixed * 0.5;
  const hra = monthlyFixed * 0.2;
  const conveyance = monthlyFixed >= 20000 ? 1600 : 0;
  const special = Math.max(0, monthlyFixed - basic - hra - conveyance);
  return {
    ctc_annual: ctc.toFixed(2),
    basic_monthly: basic.toFixed(2),
    hra_monthly: hra.toFixed(2),
    conveyance_monthly: conveyance.toFixed(2),
    special_allowance_monthly: special.toFixed(2),
    other_allowances_monthly: "0.00",
  };
}

export function computeMonthlyGross(fields: Partial<CompBreakupFields>): number {
  return (
    (Number(fields.basic_monthly) || 0) +
    (Number(fields.hra_monthly) || 0) +
    (Number(fields.conveyance_monthly) || 0) +
    (Number(fields.special_allowance_monthly) || 0) +
    (Number(fields.other_allowances_monthly) || 0)
  );
}
