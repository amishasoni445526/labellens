import { pipeline } from '@huggingface/transformers';

const MODEL_ID = 'HuggingFaceTB/SmolLM2-360M-Instruct';
let generatorPromise = null;

async function getGenerator(onProgress) {
  if (!generatorPromise) {
    const device = typeof navigator !== 'undefined' && 'gpu' in navigator ? 'webgpu' : 'wasm';
    generatorPromise = pipeline('text-generation', MODEL_ID, {
      dtype: 'q4',
      device,
      progress_callback: (info) => {
        if (typeof onProgress === 'function' && info?.progress != null) {
          onProgress({
            status: info.status || 'loading',
            progress: Math.round(info.progress),
            file: info.file || '',
          });
        }
      },
    }).catch((err) => {
      generatorPromise = null;
      throw err;
    });
  }
  return generatorPromise;
}

function safeFallbackExplanation(rawName) {
  return {
    raw_name: rawName,
    display_name: rawName,
    category: 'food ingredient',
    explanation: `${rawName} is a listed food ingredient or formulation component. Check product context for exact role.`,
    health_concerns: 'No specific additive concern flagged; check personal allergies or dietary limits.',
    source: 'client_ai',
  };
}

/**
 * Explain unknown food ingredients locally in the browser using a tiny Transformers.js model
 * (zero external LLM API calls). Falls back cleanly if WebGPU/WASM fails.
 */
export async function explainUnknownIngredientsLocally(unknownNames, onProgress) {
  if (!unknownNames || unknownNames.length === 0) return [];

  let generator = null;
  try {
    generator = await getGenerator(onProgress);
  } catch {
    return unknownNames.map(safeFallbackExplanation);
  }

  const results = [];
  for (const rawName of unknownNames) {
    try {
      const prompt = [
        {
          role: 'system',
          content:
            'You are a concise food-label helper. Reply ONLY with valid JSON containing keys: display_name, category, explanation, health_concerns.',
        },
        {
          role: 'user',
          content: `Explain this packaged food ingredient in plain English in 1-2 short sentences: "${rawName}".`,
        },
      ];
      const output = await generator(prompt, { max_new_tokens: 120, do_sample: false });
      const generated = output?.[0]?.generated_text?.at(-1)?.content || '';
      const jsonMatch = generated.match(/\{[\s\S]*\}/);
      if (jsonMatch) {
        const parsed = JSON.parse(jsonMatch[0]);
        results.push({
          raw_name: rawName,
          display_name: String(parsed.display_name || rawName).slice(0, 200),
          category: String(parsed.category || 'ingredient').slice(0, 60),
          explanation: String(parsed.explanation || safeFallbackExplanation(rawName).explanation).slice(0, 1000),
          health_concerns: String(parsed.health_concerns || 'None commonly reported.').slice(0, 500),
          source: 'client_ai',
        });
        continue;
      }
      results.push(safeFallbackExplanation(rawName));
    } catch {
      results.push(safeFallbackExplanation(rawName));
    }
  }
  return results;
}
