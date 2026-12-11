import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import DisclaimerBanner from '../components/DisclaimerBanner';
import CustomHealthReportCard from '../components/CustomHealthReportCard';

describe('UI Components', () => {
  it('renders ScoreBadge grade and 0-100 score', () => {
    render(<ScoreBadge grade="B" score={74} />);
    expect(screen.getByText('B')).toBeInTheDocument();
    expect(screen.getByText('74')).toBeInTheDocument();
  });

  it('renders AllergenAlert warnings with matched terms', () => {
    render(
      <AllergenAlert
        allergens={[
          { allergen: 'Milk', matched_terms: ['whey'], source: 'deterministic' },
        ]}
      />
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Milk');
    expect(screen.getByRole('alert')).toHaveTextContent('whey');
  });

  it('renders visible medical disclaimer banner', () => {
    render(<DisclaimerBanner />);
    expect(screen.getByRole('note')).toHaveTextContent('Informational only, not medical advice.');
  });

  it('renders CustomHealthReportCard verdict and safe serving guidance', () => {
    render(
      <CustomHealthReportCard
        report={{
          verdict: 'Avoid',
          headline: 'Avoid Choco Biscuit based on your PCOD/PCOS profile.',
          safe_serving_advice: '0g recommended.',
          safe_serving_grams: 0,
          condition_impacts: ['High sugar spikes insulin.'],
          gym_fitness_fit: 'Low protein.',
          better_alternative_tip: 'Try roasted almonds.',
          source: 'deterministic',
        }}
      />
    );
    expect(screen.getByText('Avoid')).toBeInTheDocument();
    expect(screen.getByText(/0g max/i)).toBeInTheDocument();
  });
});
