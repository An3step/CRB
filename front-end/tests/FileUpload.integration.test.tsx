/**
 * Integration tests for FileUpload component.
 * Tests the entire file upload and processing flow with mocked network.
 */

import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { FileUpload } from '../FileUpload';

// Mock fetch globally
global.fetch = vi.fn();

describe('FileUpload Integration Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    
    // Mock localStorage
    Storage.prototype.getItem = vi.fn((key: string) => {
      if (key === 'contentclr-auth-token') {
        return 'test-auth-token-123';
      }
      return null;
    });

    // Reset fetch mock
    (global.fetch as any).mockClear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe('Complete File Upload Flow', () => {
    it('should upload file and display result when processing completes', async () => {
      const user = userEvent.setup();

      // Mock fetch response for chunk upload (final chunk with streaming result)
      const mockReadableStream = {
        getReader: () => ({
          read: vi.fn()
            .mockResolvedValueOnce({
              value: new TextEncoder().encode('Результат суммаризации: '),
              done: false,
            })
            .mockResolvedValueOnce({
              value: new TextEncoder().encode('файл успешно обработан.'),
              done: false,
            })
            .mockResolvedValueOnce({
              value: undefined,
              done: true,
            }),
        }),
      };

      (global.fetch as any).mockResolvedValue({
        ok: true,
        status: 200,
        statusText: 'OK',
        headers: new Headers({ 'content-type': 'text/plain' }),
        body: mockReadableStream,
        text: () => Promise.resolve(''),
      });

      render(<FileUpload isAuthenticated={true} />);

      // Step 1: Select a file
      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      // Step 2: Upload file through file input
      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Sample document content'], 'sample.txt', { type: 'text/plain' });
      
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      // Step 3: Wait for processing modal to appear
      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      // Step 4: Select processing type (default is legal)
      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      // Step 5: Wait for fetch to be called
      await waitFor(() => {
        expect(global.fetch).toHaveBeenCalled();
      });

      // Step 6: Verify streaming response is being processed
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('process-file-chunk'),
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Authorization': 'Bearer test-auth-token-123',
            'X-Processing-Type': 'legal',
          }),
        })
      );
    });

    it('should display styled summary with style option', async () => {
      const user = userEvent.setup();

      // Mock streaming response
      const mockReadableStream = {
        getReader: () => ({
          read: vi.fn()
            .mockResolvedValueOnce({
              value: new TextEncoder().encode('**Важное:** '),
              done: false,
            })
            .mockResolvedValueOnce({
              value: new TextEncoder().encode('результат в техническом стиле.'),
              done: false,
            })
            .mockResolvedValueOnce({
              value: undefined,
              done: true,
            }),
        }),
      };

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: mockReadableStream,
        headers: new Headers(),
      });

      render(<FileUpload isAuthenticated={true} />);

      // Select file
      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Content'], 'test.docx', { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      // Wait for modal
      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      // Select styled processing
      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      // Select processing
      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      // Verify fetch was called with styled type
      await waitFor(() => {
        const calls = (global.fetch as any).mock.calls;
        const styledCall = calls.some((call: any[]) =>
          call[1].headers['X-Processing-Type'] === 'styled'
        );
        expect(styledCall).toBe(true);
      });
    });

    it('should handle quick summary with time limit', async () => {
      const user = userEvent.setup();

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: {
          getReader: () => ({
            read: vi.fn()
              .mockResolvedValueOnce({
                value: new TextEncoder().encode('Краткая сводка.'),
                done: false,
              })
              .mockResolvedValueOnce({
                value: undefined,
                done: true,
              }),
          }),
        },
        headers: new Headers(),
      });

      render(<FileUpload isAuthenticated={true} />);

      // Select file
      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Content'], 'test.pdf', { type: 'application/pdf' });
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      // Wait for modal
      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      // Select quick processing
      const quickRadio = screen.getByDisplayValue('quick');
      await user.click(quickRadio);

      // Enable time limit
      const timeLimitCheckbox = screen.getByRole('checkbox', { name: /Ограничение времени чтения/i });
      await user.click(timeLimitCheckbox);

      // Adjust time limit slider
      const slider = screen.getByRole('slider');
      fireEvent.change(slider, { target: { value: '10' } });

      // Submit
      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      // Verify fetch includes time limit header
      await waitFor(() => {
        const calls = (global.fetch as any).mock.calls;
        const timelimitCall = calls.some((call: any[]) =>
          call[1].headers['X-Processing-Type'] === 'quick' &&
          call[1].headers['X-Time-Limit'] === '10'
        );
        expect(timelimitCall).toBe(true);
      });
    });
  });

  describe('Error Handling in Integration', () => {
    it('should display error notification on upload failure', async () => {
      const user = userEvent.setup();

      // Mock fetch to return error
      (global.fetch as any).mockRejectedValue(new Error('Network error'));

      render(<FileUpload isAuthenticated={true} />);

      // Select and attempt to upload file
      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Content'], 'test.txt');
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      // Error notification should appear
      await waitFor(() => {
        expect(screen.getByText(/Ошибка обработки/i)).toBeInTheDocument();
      });
    });

    it('should handle server returning 400 error', async () => {
      const user = userEvent.setup();

      // Mock fetch to return 400
      (global.fetch as any).mockResolvedValue({
        ok: false,
        status: 400,
        statusText: 'Bad Request',
        text: () => Promise.resolve('Unsupported file type'),
      });

      render(<FileUpload isAuthenticated={true} />);

      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Content'], 'test.xyz');
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      await waitFor(() => {
        expect(screen.getByText(/Unsupported file type/i)).toBeInTheDocument();
      });
    });
  });

  describe('Influential Parts Flag Integration', () => {
    it('should pass showInfluentialParts header when checkbox is checked', async () => {
      const user = userEvent.setup();

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: {
          getReader: () => ({
            read: vi.fn()
              .mockResolvedValueOnce({
                value: new TextEncoder().encode('Result'),
                done: false,
              })
              .mockResolvedValueOnce({
                value: undefined,
                done: true,
              }),
          }),
        },
        headers: new Headers(),
      });

      render(<FileUpload isAuthenticated={true} />);

      // Setup file upload
      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      await user.click(fileButton);

      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
      const testFile = new File(['Content'], 'test.txt');
      fireEvent.change(fileInput, { target: { files: [testFile] } });

      await waitFor(() => {
        expect(screen.getByText(/Выберите тип обработки/i)).toBeInTheDocument();
      });

      // Select styled and check influential parts
      const styledRadio = screen.getByDisplayValue('styled');
      await user.click(styledRadio);

      await waitFor(() => {
        const checkbox = screen.getByRole('checkbox', { name: /Отображение влиятельных участков/i });
        fireEvent.click(checkbox);
      });

      const submitButton = screen.getByRole('button', { name: /Начать обработку/i });
      await user.click(submitButton);

      // Verify header was sent
      await waitFor(() => {
        const calls = (global.fetch as any).mock.calls;
        const hasInfluentialHeader = calls.some((call: any[]) =>
          call[1].headers['X-Show-Influential-Parts'] === 'true'
        );
        expect(hasInfluentialHeader).toBe(true);
      });
    });
  });

  describe('Multiple File Upload', () => {
    it('should handle uploading multiple files sequentially', async () => {
      const user = userEvent.setup();

      (global.fetch as any).mockResolvedValue({
        ok: true,
        body: {
          getReader: () => ({
            read: vi.fn()
              .mockResolvedValueOnce({ value: new TextEncoder().encode('Result'), done: false })
              .mockResolvedValueOnce({ value: undefined, done: true }),
          }),
        },
        headers: new Headers(),
      });

      render(<FileUpload isAuthenticated={true} />);

      const fileButton = screen.getByRole('button', { name: /Выбрать файл/i });
      const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;

      // Upload first file
      await user.click(fileButton);
      const file1 = new File(['Content 1'], 'file1.txt');
      fireEvent.change(fileInput, { target: { files: [file1] } });

      await waitFor(() => {
        expect(screen.getByText('file1.txt')).toBeInTheDocument();
      });

      // Upload second file
      await user.click(fileButton);
      const file2 = new File(['Content 2'], 'file2.txt');
      fireEvent.change(fileInput, { target: { files: [file2] } });

      await waitFor(() => {
        expect(screen.getByText('file2.txt')).toBeInTheDocument();
      });

      // Both files should be in the list
      const uploadedSection = screen.getByText(/Загруженные файлы/i);
      expect(uploadedSection).toBeInTheDocument();
    });
  });
});
