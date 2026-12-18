/**
 * Split an ingredient list string on commas/semicolons while respecting parentheses,
 * e.g. "Acidity Regulator (INS 330, INS 331)" stays a single token.
 */
export function splitIngredientsList(ingredientsText) {
  if (!ingredientsText) return [];
  const items = [];
  let current = '';
  let depth = 0;

  for (const ch of ingredientsText) {
    if (ch === '(' || ch === '[') {
      depth += 1;
      current += ch;
    } else if ((ch === ')' || ch === ']') && depth > 0) {
      depth -= 1;
      current += ch;
    } else if ((ch === ',' || ch === ';') && depth === 0) {
      const cleaned = current.replace(/\s+/g, ' ').replace(/\.$/, '').trim();
      if (cleaned) items.push(cleaned);
      current = '';
    } else {
      current += ch;
    }
  }

  const tail = current.replace(/\s+/g, ' ').replace(/\.$/, '').trim();
  if (tail) items.push(tail);
  return items.slice(0, 120);
}

function matchNumber(text, regex) {
  const m = text.match(regex);
  if (!m) return null;
  const val = parseFloat(m[1]);
  return Number.isFinite(val) ? val : null;
}

/**
 * Deterministic structured parser converting raw OCR text into
 * { serving_size, ingredients, nutrition }.
 * Handles both EU/Indian labels (kcal/kJ, Total/Added Sugars) and US labels ("Calories 120").
 */
export function parseLabelText(rawText) {
  const text = (rawText || '').replace(/\r/g, '\n');

  const servingMatch = text.match(/serving\s*size\s*[:\-]?\s*([^\n]{2,45})/i);
  const servingSize = servingMatch ? servingMatch[1].trim() : '100g';

  const isPer100 = /per\s*100\s*(g|ml)/i.test(text);
  const basis = isPer100 ? 'per_100g' : servingMatch ? 'per_serving' : 'per_100g';

  let ingredientsBlock = '';
  const ingMatch = text.match(
    /ingredients?\s*[:\-]?\s*([\s\S]+?)(?=\n\s*(?:nutrition|allergen|contains|storage|best before|manufactured|net weight|$))/i
  );
  if (ingMatch) {
    ingredientsBlock = ingMatch[1];
  }
  const ingredients = splitIngredientsList(ingredientsBlock);

  const energyKcal =
    matchNumber(text, /(?:energy|calories)[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*k?cal/i) ??
    matchNumber(text, /\bcalories\s*[:\-]?\s*(\d+(?:\.\d+)?)\b/i);
  const energyKj = matchNumber(text, /energy[\s\S]{0,35}?(\d+(?:\.\d+)?)\s*kj/i);
  const addedSugarsG = matchNumber(text, /added\s*sugars?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const sugarsG =
    matchNumber(text, /total\s*sugars?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i) ??
    matchNumber(text, /(?<!added\s)sugars?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const satFatG = matchNumber(text, /saturated\s*fat(?:ty\s*acids)?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const transFatG = matchNumber(text, /trans\s*fat(?:ty\s*acids)?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  let sodiumMg = matchNumber(text, /sodium[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*mg/i);
  if (sodiumMg === null) {
    const sodiumG = matchNumber(text, /sodium[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g\b/i);
    if (sodiumG !== null) sodiumMg = Math.round(sodiumG * 1000 * 100) / 100;
  }
  const saltG = matchNumber(text, /salt[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const fibreG = matchNumber(text, /(?:dietary\s*)?fib(?:er|re)[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const proteinG = matchNumber(text, /protein[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);

  return {
    serving_size: servingSize,
    ingredients,
    nutrition: {
      energy_kcal: energyKcal,
      energy_kj: energyKj,
      sugars_g: sugarsG,
      added_sugars_g: addedSugarsG,
      saturated_fat_g: satFatG,
      trans_fat_g: transFatG,
      sodium_mg: sodiumMg,
      salt_g: saltG,
      fibre_g: fibreG,
      protein_g: proteinG,
      basis,
    },
  };
}
