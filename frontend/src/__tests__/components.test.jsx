import { describe, expect, it } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import DisclaimerBanner from '../components/DisclaimerBanner';
import CustomHealthReportCard from '../components/CustomHealthReportCard';
import IngredientCard from '../components/IngredientCard';
import PortionCalculatorCard from '../components/PortionCalculatorCard';
import MedicalConditionPicker from '../components/MedicalConditionPicker';
import SimpleReportSummary from '../components/SimpleReportSummary';
import { computeDraftScore, computeLiveBmi } from '../utils/dateAndScore';

describe('UI Components', () => {
  it('renders ScoreBadge grade, score, and NOVA badge', () => {
    render(<ScoreBadge grade="B" score={74} offMeta={{ nova_group: 2, ecoscore_grade: 'A' }} />);
    expect(screen.getByLabelText(/Nutrition score B, 74 out of 100/i)).toBeInTheDocument();
    expect(screen.getByText('74')).toBeInTheDocument();
    expect(screen.getByText(/NOVA 2/i)).toBeInTheDocument();
    expect(screen.getByText(/Eco-Score A/i)).toBeInTheDocument();
  });

  it('renders ScoreBadge Incomplete state when nutrition is missing', () => {
    render(<ScoreBadge grade="N/A" score={null} />);
    expect(screen.getByText('N/A')).toBeInTheDocument();
    expect(screen.getByText('Incomplete')).toBeInTheDocument();
  });

  it('separates Contains allergens from May Contain traces', () => {
    render(
      <AllergenAlert
        allergens={[
          { allergen: 'Milk', matched_terms: ['whey'], source: 'deterministic', severity: 'contains' },
          { allergen: 'Peanuts', matched_terms: ['peanuts'], source: 'deterministic', severity: 'may_contain' },
        ]}
      />
    );
    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent(/Contains Allergens/i);
    expect(alert).toHaveTextContent(/May Contain/i);
    expect(alert).toHaveTextContent('Milk');
    expect(alert).toHaveTextContent('Peanuts');
  });

  it('renders Groq AI badge accurately on IngredientCard', () => {
    render(
      <IngredientCard
        item={{
          raw_name: 'INS 322',
          display_name: 'Soy Lecithin',
          category: 'emulsifier',
          explanation: 'Keeps ingredients blended.',
          health_concerns: 'Contains soy.',
          source: 'groq_ai',
        }}
      />
    );
    expect(screen.getByText('Groq AI')).toBeInTheDocument();
  });

  it('renders visible medical disclaimer banner', () => {
    render(<DisclaimerBanner />);
    expect(screen.getByRole('note')).toHaveTextContent('Informational only, not medical advice.');
  });

  it('renders CustomHealthReportCard action buttons, compensation warning, swaps, and shopping links', () => {
    render(
      <CustomHealthReportCard
        report={{
          verdict: 'Avoid',
          headline: 'Avoid Choco Biscuit based on your PCOD/PCOS profile.',
          safe_serving_advice: '0g recommended.',
          safe_serving_grams: 0,
          portion_equivalent: '0g — skip this product',
          can_compensate: false,
          compensation_tips: ['You cannot compensate for an allergy trigger.'],
          recommended_swaps: [
            {
              name: 'Roasted Makhana',
              reason: 'Light low-GI snack.',
              search_query: 'roasted makhana',
              links: {
                amazon: 'https://www.amazon.in/s?k=roasted+makhana',
                swiggy: 'https://www.swiggy.com/instamart/search?query=roasted+makhana',
                blinkit: 'https://blinkit.com/s/?q=roasted+makhana',
                zomato: 'https://www.zomato.com/search?q=roasted+makhana',
                bigbasket: 'https://www.bigbasket.com/ps/?q=roasted+makhana',
              },
            },
          ],
          is_personalized: true,
          condition_impacts: ['High sugar spikes insulin.'],
          gym_fitness_fit: 'Low protein.',
          better_alternative_tip: 'Try roasted makhana.',
          source: 'deterministic',
        }}
        familyVerdicts={[
          {
            profile_id: 'p1',
            name: 'Mom',
            relationship_label: 'Mother',
            verdict: 'Avoid',
            headline: 'Contains wheat.',
            top_reason: 'AVOID (Celiac)',
          },
        ]}
        onTogglePersonalized={() => {}}
      />
    );
    expect(screen.getAllByText('Avoid').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Max 0g \/ day/i)).toBeInTheDocument();
    expect(screen.getByText('Mom')).toBeInTheDocument();
    expect(screen.getByText('Switch to General')).toBeInTheDocument();

    fireEvent.click(screen.getByText('How to compensate?'));
    expect(screen.getByText('Cannot compensate for this trigger')).toBeInTheDocument();

    fireEvent.click(screen.getByText('What else can I eat?'));
    expect(screen.getByText('Roasted Makhana')).toBeInTheDocument();
    expect(screen.getByText('Amazon')).toBeInTheDocument();
    expect(screen.getByText('Swiggy')).toBeInTheDocument();
    expect(screen.getByText('Blinkit')).toBeInTheDocument();
    expect(screen.getByText('Zomato')).toBeInTheDocument();
    expect(screen.getByText('BigBasket')).toBeInTheDocument();
  });

  it('updates PortionCalculatorCard macros when slider changes', () => {
    render(
      <PortionCalculatorCard
        isGuest
        scan={{
          id: 'guest-preview',
          product_name: 'Oats',
          serving_size: '50g',
          score_breakdown: {
            per_100g: {
              energy_kj: 1673.6, // 400 kcal
              protein_g: 12,
              sugars_g: 8,
              salt_g: 0.5,
              saturated_fat_g: 2,
              fibre_g: 10,
            },
          },
        }}
        budget={{ calories_kcal: 2000, protein_g: 80, sugars_g: 32, sodium_mg: 2000, sat_fat_g: 20, fibre_g: 28 }}
      />
    );
    expect(screen.getByText('200')).toBeInTheDocument(); // 50g = 200 kcal
    fireEvent.click(screen.getByText('100g'));
    expect(screen.getByText('400')).toBeInTheDocument(); // 100g = 400 kcal
    expect(screen.getByText(/2\.0 tsp/i)).toBeInTheDocument(); // 8g sugar = 2 tsp
  });

  it('filters 39+ conditions in MedicalConditionPicker and computes live BMI & draft score', () => {
    let picked = '';
    render(<MedicalConditionPicker selected={['PCOD / PCOS']} onToggle={(c) => { picked = c; }} />);
    const input = screen.getByLabelText(/Search medical conditions/i);
    fireEvent.change(input, { target: { value: 'gout' } });
    fireEvent.click(screen.getByText('Gout / High Uric Acid'));
    expect(picked).toBe('Gout / High Uric Acid');

    expect(computeLiveBmi(70, 175)).toBe(22.9);
    expect(computeDraftScore({}, '100g', 'general').grade).toBe('N/A');
    expect(computeDraftScore({ energy_kcal: 370, sugars_g: 1, protein_g: 13, fibre_g: 10 }, '100g', 'general').grade).toBe('A');
  });

  it('renders SimpleReportSummary compact card and expands to full details', () => {
    let expanded = false;
    render(
      <SimpleReportSummary
        onExpandFull={() => { expanded = true; }}
        scan={{
          product_name: 'Cream Biscuit',
          score_grade: 'E',
          score_numeric: 22,
          allergens: [{ allergen: 'Milk', severity: 'contains' }],
          off_meta: { nova_group: 4 },
          score_breakdown: {
            per_100g: { energy_kj: 2092, sugars_g: 28, protein_g: 6, salt_g: 0.5 },
          },
          health_report: {
            verdict: 'Avoid',
            headline: 'Avoid Cream Biscuit.',
            safe_serving_grams: 0,
            portion_equivalent: '0g — skip this product',
            can_compensate: false,
            compensation_tips: ['Cannot compensate for this allergen.'],
            condition_impacts: ['High sugar spikes insulin.'],
            recommended_swaps: [
              {
                name: 'Roasted Makhana',
                reason: 'Lighter crunchy snack.',
                links: { amazon: 'https://www.amazon.in/s?k=makhana' },
              },
            ],
          },
        }}
      />
    );
    expect(screen.getByText('22/100')).toBeInTheDocument();
    expect(screen.getByText('Roasted Makhana')).toBeInTheDocument();
    fireEvent.click(screen.getByText(/See Full Breakdown/i));
    expect(expanded).toBe(true);
  });
});
