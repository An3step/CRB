/**
 * Unit tests for ProcessingModal component.
 * Mocks callbacks and user interactions.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ProcessingModal } from '../ProcessingModal';

describe('ProcessingModal Component Unit Tests', () => {
  const mockOnClose = vi.fn();
  const mockOnSubmit = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Modal Rendering', () => {
    it('should render modal with file upload success message', () => {
      render(
        <ProcessingModal
          fileName="document.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      expect(screen.getByText(/Файл успешно загружен/i)).toBeInTheDocument();
      expect(screen.getByText('document.txt')).toBeInTheDocument();
    });

    it('should display close button', () => {
      render(
        <ProcessingModal
          fileName="test.pdf"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const closeButton = screen.getByRole('button', { name: '' }).closest('button');
      expect(closeButton).toBeInTheDocument();
    });
  });

  describe('Processing Type Selection', () => {
    it('should display all three processing type options', () => {
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      expect(screen.getByText(/Юридическая суммаризация/i)).toBeInTheDocument();
      expect(screen.getByText(/Стилистическая суммаризация/i)).toBeInTheDocument();
      expect(screen.getByText(/Быстрая краткая суммаризация/i)).toBeInTheDocument();
    });

    it('should have legal as default selection', () => {
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const legalRadio = screen.getByDisplayValue('legal') as HTMLInputElement;
      expect(legalRadio.checked).toBe(true);
    });

    it('should allow selection of styled processing', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      expect((styledRadio as HTMLInputElement).checked).toBe(true);
    });

    it('should allow selection of quick processing', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const quickRadio = screen.getByDisplayValue('quick');
      await user.click(quickRadio);

      expect((quickRadio as HTMLInputElement).checked).toBe(true);
    });
  });

  describe('Additional Options for Styled Mode', () => {
    it('should show style options when styled is selected', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      await waitFor(() => {
        expect(screen.getByText(/Выберите стиль суммаризации/i)).toBeInTheDocument();
        expect(screen.getByText(/Неформальный/i)).toBeInTheDocument();
        expect(screen.getByText(/Технический/i)).toBeInTheDocument();
      });
    });

    it('should show influential parts checkbox for styled', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      await waitFor(() => {
        expect(screen.getByText(/Отображение влиятельных участков текста/i)).toBeInTheDocument();
      });
    });

    it('should allow selection of influential parts checkbox', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      await waitFor(() => {
        const checkbox = screen.getByRole('checkbox', { name: /Отображение влиятельных участков/i });
        fireEvent.click(checkbox);
        expect((checkbox as HTMLInputElement).checked).toBe(true);
      });
    });
  });

  describe('Additional Options for Quick Mode', () => {
    it('should show bold highlighting checkbox for quick', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const quickRadio = screen.getByDisplayValue('quick');
      await user.click(quickRadio);

      await waitFor(() => {
        expect(screen.getByText(/Выделить важные фрагменты ответа жирным/i)).toBeInTheDocument();
      });
    });

    it('should show time limit option for quick', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const quickRadio = screen.getByDisplayValue('quick');
      await user.click(quickRadio);

      await waitFor(() => {
        expect(screen.getByText(/Ограничение времени чтения/i)).toBeInTheDocument();
      });
    });

    it('should allow time limit adjustment', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const quickRadio = screen.getByDisplayValue('quick');
      await user.click(quickRadio);

      await waitFor(() => {
        const timeLimitCheckbox = screen.getByRole('checkbox', { name: /Ограничение времени чтения/i });
        fireEvent.click(timeLimitCheckbox);
      });

      await waitFor(() => {
        const slider = screen.getByRole('slider');
        expect(slider).toBeInTheDocument();
      });
    });
  });

  describe('Form Submission', () => {
    it('should call onSubmit with correct options for legal type', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      expect(mockOnSubmit).toHaveBeenCalledWith('legal', {});
    });

    it('should call onSubmit with style option for styled type', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      expect(mockOnSubmit).toHaveBeenCalled();
      const call = mockOnSubmit.mock.calls[0];
      expect(call[0]).toBe('styled');
      expect(call[1]).toHaveProperty('style');
    });

    it('should include showInfluentialParts in options if checked', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      await waitFor(() => {
        const checkbox = screen.getByRole('checkbox', { name: /Отображение влиятельных участков/i });
        fireEvent.click(checkbox);
      });

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      const call = mockOnSubmit.mock.calls[0];
      expect(call[1]).toHaveProperty('showInfluentialParts', true);
    });
  });

  describe('Loading State', () => {
    it('should disable submit button when loading', () => {
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={true}
          fragmentsSent={5}
        />
      );

      const submitButton = screen.getByRole('button', { name: /Обработка/i });
      expect(submitButton).toBeDisabled();
    });

    it('should display fragments sent counter', () => {
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={true}
          fragmentsSent={3}
        />
      );

      expect(screen.getByText('3')).toBeInTheDocument();
    });

    it('should show loading spinner in submit button', () => {
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={true}
        />
      );

      expect(screen.getByText(/Обработка/i)).toBeInTheDocument();
    });
  });

  describe('Modal Closure', () => {
    it('should call onClose when close button is clicked', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      // Find close button (usually X icon in top-right)
      const closeButtons = screen.getAllByRole('button');
      const closeButton = closeButtons[0]; // Usually the X icon is first

      await user.click(closeButton);
      expect(mockOnClose).toHaveBeenCalled();
    });

    it('should call onClose when cancel button is clicked', async () => {
      const user = userEvent.setup();
      render(
        <ProcessingModal
          fileName="test.txt"
          onClose={mockOnClose}
          onSubmit={mockOnSubmit}
          isLoading={false}
        />
      );

      const cancelButton = screen.getByRole('button', { name: /Отмена/i });
      await user.click(cancelButton);
      expect(mockOnClose).toHaveBeenCalled();
    });
  });
});
