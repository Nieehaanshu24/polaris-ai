import { afterEach, describe, it, expect } from 'vitest';
import React from 'react';
import { cleanup, render, screen } from '@testing-library/react';
import { CandidateCard } from './components/CandidateCard';

describe('CandidateCard', () => {
  afterEach(() => cleanup());

  it('renders candidate name and overall score correctly', () => {
    const mockResult = {
      _id: 'visible-123',
      candidate_name: 'John Doe',
      current_role: 'Software Engineer',
      overall_score: 85,
      shortlist_recommendation: 'Yes',
      skills_match: {}
    };

    render(<CandidateCard result={mockResult} isBlindMode={false} />);
    
    // Check name
    expect(screen.getByText('John Doe')).toBeInTheDocument();
    
    // Check score
    expect(screen.queryAllByText(/85/).length).toBeGreaterThan(0);
    
    // Check recommendation
    expect(screen.getByText('Yes')).toBeInTheDocument();
  });

  it('hides name when blind mode is enabled', () => {
    const mockResult = {
      _id: 'blind-123',
      candidate_name: 'John Doe',
      overall_score: 85,
      shortlist_recommendation: 'Yes',
    };

    render(<CandidateCard result={mockResult} isBlindMode={true} />);
    
    expect(screen.queryByText('John Doe')).not.toBeInTheDocument();
    expect(screen.getByText('Redacted Candidate')).toBeInTheDocument();
  });
});
