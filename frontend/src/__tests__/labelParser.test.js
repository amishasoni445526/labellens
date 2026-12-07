import { describe, expect, it } from 'vitest';
import { parseLabelText, splitIngredientsList } from '../services/labelParser';

describe('splitIngredientsList', () => {
  it('keeps parenthesized additive lists intact', () => {
    const items = splitIngredientsList(
      'Wheat Flour, Acidity Regulator (INS 330, INS 331), Sugar, Soy Lecithin.'
    );
    expect(items).toEqual([
      'Wheat Flour',
      'Acidity Regulator (INS 330, INS 331)',
      'Sugar',
      'Soy Lecithin',
    ]);
  });
});

describe('parseLabelText', () => {
  it('extracts serving size, ingredients, and nutrition metrics', () => {
    const sample = `
      Serving Size: 30g
      Ingredients: Rolled Oats, Sugar, Whey Powder, Salt
      Nutrition Facts per 100g
      Energy: 410 kcal
      Total Sugars: 14.5g
      Saturated Fat: 2.1g
      Trans Fat: 0g
      Sodium: 220 mg
      Dietary Fibre: 7.8g
      Protein: 11.2g
    `;
    const parsed = parseLabelText(sample);
    expect(parsed.serving_size).toBe('30g');
    expect(parsed.ingredients).toEqual(['Rolled Oats', 'Sugar', 'Whey Powder', 'Salt']);
    expect(parsed.nutrition.basis).toBe('per_100g');
    expect(parsed.nutrition.energy_kcal).toBe(410);
    expect(parsed.nutrition.sugars_g).toBe(14.5);
    expect(parsed.nutrition.saturated_fat_g).toBe(2.1);
    expect(parsed.nutrition.sodium_mg).toBe(220);
    expect(parsed.nutrition.fibre_g).toBe(7.8);
    expect(parsed.nutrition.protein_g).toBe(11.2);
  });

  it('extracts Per 100 g column from multi-column Indian snack label tables', () => {
    const snack = `
      Nutrition Information (Approx.)
      Serving Size: 1/3 cup (30g)
      Typical Values Per 100 g Per Serve % RDA*
      Energy 545 kcal / 164 kcal /
      2280 kJ 684 kJ 8.2%
      Protein 16 g 5 g -
      Total Carbohydrates 46 g 14 g -
      Dietary Fiber 9 g 3 g -
      Total Sugars 12 g 4 g -
      Added Sugars 10 g 3 g 6.0%
      Total Fat 33 g 10 g 14.9%
      Saturated Fat 3 g < 1 g 3.5%
      Trans Fat 0 g 0 g < 0.1%
      Sodium 753 mg 226 mg 11.3%
    `;
    const parsed = parseLabelText(snack);
    expect(parsed.serving_size).toBe('1/3 cup (30g)');
    expect(parsed.nutrition.basis).toBe('per_100g');
    expect(parsed.nutrition.energy_kcal).toBe(545);
    expect(parsed.nutrition.protein_g).toBe(16);
    expect(parsed.nutrition.fibre_g).toBe(9);
    expect(parsed.nutrition.sugars_g).toBe(12);
    expect(parsed.nutrition.saturated_fat_g).toBe(3);
    expect(parsed.nutrition.trans_fat_g).toBe(0);
    expect(parsed.nutrition.sodium_mg).toBe(753);
  });
});
