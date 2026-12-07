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
});
