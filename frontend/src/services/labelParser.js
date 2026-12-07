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
 */
export function parseLabelText(rawText) {
  const text = (rawText || '').replace(/\r/g, '\n');

  // Extract serving size
  const servingMatch = text.match(/serving\s*size\s*[:\-]?\s*([^\n]{2,45})/i);
  const servingSize = servingMatch ? servingMatch[1].trim() : '100g';

  // Detect whether values are per 100g/100ml or per serving
  const isPer100 = /per\s*100\s*(g|ml)/i.test(text);
  const basis = isPer100 ? 'per_100g' : servingMatch ? 'per_serving' : 'per_100g';

  // Extract ingredients block (stop before Nutrition/Contains/Storage/Manufactured)
  let ingredientsBlock = '';
  const ingMatch = text.match(
    /ingredients?\s*[:\-]?\s*([\s\S]+?)(?=\n\s*(?:nutrition|allergen|contains|storage|best before|manufactured|net weight|$))/i
  );
  if (ingMatch) {
    ingredientsBlock = ingMatch[1];
  }
  const ingredients = splitIngredientsList(ingredientsBlock);

  // Extract nutrition metrics (handles multi-column Per 100g | Per Serve tables by taking first column)
  const energyKcal = matchNumber(text, /(?:energy|calories)[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*k?cal/i);
  const energyKj = matchNumber(text, /energy[\s\S]{0,35}?(\d+(?:\.\d+)?)\s*kj/i);
  const sugarsG = matchNumber(text, /(?:total\s*)?sugars?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const satFatG = matchNumber(text, /saturated\s*fat(?:ty\s*acids)?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const transFatG = matchNumber(text, /trans\s*fat(?:ty\s*acids)?[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*g/i);
  const sodiumMg = matchNumber(text, /sodium[^\n\d]{0,16}(\d+(?:\.\d+)?)\s*mg/i);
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
