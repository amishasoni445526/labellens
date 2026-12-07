import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import ScoreBadge from '../components/ScoreBadge';
import AllergenAlert from '../components/AllergenAlert';
import DisclaimerBanner from '../components/DisclaimerBanner';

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
});
