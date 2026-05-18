import { useState, useRef, type ChangeEvent, type DragEvent } from 'react';
import { Upload, File as FileIcon, X, CheckCircle, Loader2 } from 'lucide-react';
import { ProcessingModal } from './ProcessingModal';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

interface FileUploadProps {
  isAuthenticated: boolean;
}

interface UploadedFile {
  id: string;
  name: string;
  size: number;
  file: File;
  uploadedAt: Date;
}

export function FileUpload({ isAuthenticated }: FileUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [showProcessingModal, setShowProcessingModal] = useState(false);
  const [currentFileName, setCurrentFileName] = useState('');
  const [currentFileId, setCurrentFileId] = useState('');
  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [fragmentsSent, setFragmentsSent] = useState(0);
  const [showResultModal, setShowResultModal] = useState(false);
  const [resultMarkdown, setResultMarkdown] = useState('');
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    
    const files = Array.from(e.dataTransfer.files as FileList) as File[];
    processFiles(files);
  };

  const handleFileInput = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files) as File[];
      processFiles(files);
    }
  };

  const processFiles = (files: File[]) => {
    if (files.length === 0) return;

    const newFiles = files.map((file) => {
      const id = Math.random().toString(36).substring(2, 11);
      return {
        id,
        name: file.name,
        size: file.size,
        file,
        uploadedAt: new Date(),
      };
    });

    setUploadedFiles((prev) => [...prev, ...newFiles]);
    setCurrentFileId(newFiles[0].id);
    setCurrentFileName(newFiles[0].name);
    setShowProcessingModal(true);
    setNotification(null);

    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const handleProcessingSubmit = async (processingType: string, options: any) => {
    const token = localStorage.getItem('contentclr-auth-token');
    if (!token) {
      setNotification({ type: 'error', message: 'Необходимо войти в систему' });
      return;
    }

    const currentFile = uploadedFiles.find((f) => f.id === currentFileId);
    if (!currentFile) {
      setNotification({ type: 'error', message: 'Файл не найден. Пожалуйста, выберите файл снова.' });
      return;
    }

    const chunkSize = 64 * 1024;
    let sentFragments = 0;
    const uploadId = typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : Math.random().toString(36).slice(2);

    setResultMarkdown('');
    setShowResultModal(true);
    setIsProcessing(true);
    setFragmentsSent(0);
    setNotification(null);
    setShowProcessingModal(false);

    const encodedFileName = btoa(unescape(encodeURIComponent(currentFile.name)));
    const totalChunks = Math.max(1, Math.ceil(currentFile.file.size / chunkSize));

    try {
      for (let chunkIndex = 0; chunkIndex < totalChunks; chunkIndex += 1) {
        const start = chunkIndex * chunkSize;
        const end = Math.min(start + chunkSize, currentFile.file.size);
        const chunkBlob = currentFile.file.slice(start, end);

        const headers: Record<string, string> = {
          Authorization: `Bearer ${token}`,
          'X-Upload-Id': uploadId,
          'X-Chunk-Index': chunkIndex.toString(),
          'X-Chunk-Total': totalChunks.toString(),
          'X-Processing-Type': processingType,
          'X-File-Name': encodedFileName,
        };

        if (options?.style) {
          headers['X-Style'] = options.style;
        }
        if (options?.timeLimit !== undefined) {
          headers['X-Time-Limit'] = options.timeLimit.toString();
        }
        if (options?.showInfluentialParts) {
          headers['X-Show-Influential-Parts'] = 'true';
        }
        if (chunkIndex === totalChunks - 1) {
          headers['X-Chunk-Final'] = 'true';
        }

        const response = await fetch(`${API_BASE_URL}/process-file-chunk`, {
          method: 'POST',
          headers,
          body: chunkBlob,
        });

        console.debug('Chunk upload response', {
          uploadId,
          chunkIndex,
          totalChunks,
          status: response.status,
          statusText: response.statusText,
          contentType: response.headers.get('content-type'),
        });

        if (!response.ok) {
          const bodyText = await response.text();
          const errorText = bodyText || `${response.status} ${response.statusText}`;
          console.error('Ошибка загрузки фрагмента:', {
            uploadId,
            chunkIndex,
            totalChunks,
            status: response.status,
            statusText: response.statusText,
            body: errorText,
          });
          throw new Error(errorText);
        }

        sentFragments += 1;
        setFragmentsSent(sentFragments);

        if (chunkIndex === totalChunks - 1) {
          const reader = response.body?.getReader();
          if (!reader) {
              const resultText = await response.text();
              setResultMarkdown(resultText || 'Пустой результат');
            } else {
            const decoder = new TextDecoder('utf-8');
            let done = false;
            while (!done) {
              const { value, done: readerDone } = await reader.read();
              done = readerDone;
              if (value) {
                const chunkText = decoder.decode(value, { stream: true });
                  setResultMarkdown((prev) => prev + chunkText);
              }
            }
            const finalText = decoder.decode();
            if (finalText) {
                setResultMarkdown((prev) => prev + finalText);
            }
          }
          setNotification({ type: 'success', message: 'Обработка завершена. Просмотрите результат в окне.' });
        }
      }
    } catch (error) {
      console.error('Ошибка обработки:', error);
      const message = error instanceof Error ? error.message : 'Ошибка обработки файла';
      setNotification({ type: 'error', message });
    } finally {
      setIsProcessing(false);
      setShowProcessingModal(false);
    }
  };

  const handleRemoveFile = (id: string) => {
    setUploadedFiles(prev => prev.filter(file => file.id !== id));
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' Б';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' КБ';
    return (bytes / (1024 * 1024)).toFixed(1) + ' МБ';
  };

  const escapeHtml = (text: string) =>
    text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const markdownToHtml = (markdown: string) => {
    let html = escapeHtml(markdown);

    html = html.replace(/```([\s\S]*?)```/g, (_, code) =>
      `<pre class="bg-slate-100 p-4 rounded-lg overflow-x-auto"><code>${code}</code></pre>`
    );
    html = html.replace(/\[(.+?)\]\((https?:\/\/[^")]+)\)/g, '<a href="$2" target="_blank" rel="noreferrer" class="text-blue-600 underline">$1</a>');
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/__(.+?)__/g, '<strong>$1</strong>');
    html = html.replace(/`([^`]+?)`/g, '<code class="bg-gray-100 px-1 py-0.5 rounded text-xs">$1</code>');
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
    html = html.replace(/_(.+?)_/g, '<em>$1</em>');
    html = html.replace(/^(#{1,6})\s+(.+)$/gm, (_, hashes, content) => {
      const level = Math.min(hashes.length, 6);
      return `<h${level} class="mt-4 mb-2 text-gray-900">${content}</h${level}>`;
    });

    const lines = html.split(/\r?\n/);
    const blocks: string[] = [];
    let inList = false;

    lines.forEach((line) => {
      if (/^\s*$/.test(line)) {
        if (inList) {
          blocks.push('</ul>');
          inList = false;
        }
        return;
      }

      const listMatch = line.match(/^\s*[-*+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          blocks.push('<ul class="list-disc pl-6 mb-4">');
          inList = true;
        }
        blocks.push(`<li>${listMatch[1]}</li>`);
        return;
      }

      if (inList) {
        blocks.push('</ul>');
        inList = false;
      }

      if (/^<h[1-6]/.test(line) || /^<pre/.test(line)) {
        blocks.push(line);
        return;
      }

      blocks.push(`<p class="mb-4">${line}</p>`);
    });

    if (inList) {
      blocks.push('</ul>');
    }

    return `<div class="prose prose-sm max-w-none text-gray-900">${blocks.join('')}</div>`;
  };

  const ResultModal = ({ markdown, onClose, isLoading }: { markdown: string; onClose: () => void; isLoading: boolean }) => (
    <div className="fixed inset-0 bg-black bg-opacity-60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto relative">
        <button
          onClick={onClose}
          className="absolute top-6 right-6 p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors z-10"
        >
          <X className="w-6 h-6" />
        </button>

        <div className="p-8">
          <div className="mb-6">
            <h2 className="text-blue-900 text-2xl font-semibold mb-2">Результат обработки</h2>
            <p className="text-gray-600 text-sm">Результат отображается как Markdown.</p>
          </div>

          <div className="space-y-4 text-sm">
            {(!markdown || markdown.trim() === '') && isLoading ? (
              <div className="flex flex-col items-center justify-center py-12">
                <Loader2 className="w-8 h-8 animate-spin text-blue-600 mb-4" />
                <p className="text-gray-700">Скоро здесь появится результат обработки...</p>
              </div>
            ) : (
              <div
                className="prose prose-sm max-w-none text-gray-900"
                dangerouslySetInnerHTML={{ __html: markdownToHtml(markdown) }}
              />
            )}
            <button
              type="button"
              onClick={onClose}
              className="mt-4 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Закрыть
            </button>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-2xl shadow-lg p-8 mb-8">
        <h2 className="text-blue-900 mb-6">Загрузка документов</h2>
        {notification && (
          <div
            className={`mb-6 rounded-2xl border px-4 py-3 ${
              notification.type === 'success'
                ? 'border-green-200 bg-green-50 text-green-700'
                : 'border-red-200 bg-red-50 text-red-700'
            }`}
          >
            <div className="flex items-start justify-between gap-4">
              <p className="text-sm whitespace-pre-line">{notification.message}</p>
              <button
                type="button"
                onClick={() => setNotification(null)}
                className="text-gray-500 hover:text-gray-700"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </div>
        )}
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`border-2 border-dashed rounded-xl p-12 text-center transition-all ${
            isDragging
              ? 'border-blue-500 bg-blue-50'
              : 'border-gray-300 hover:border-blue-400'
          }`}
        >
          <div className="flex flex-col items-center gap-4">
            <div className={`w-16 h-16 rounded-full flex items-center justify-center ${
              isDragging ? 'bg-blue-100' : 'bg-gray-100'
            }`}>
              <Upload className={`w-8 h-8 ${isDragging ? 'text-blue-600' : 'text-gray-400'}`} />
            </div>
            
            <div>
              <p className="text-gray-700 mb-2">
                Перетащите файл сюда или
              </p>
              <button
                onClick={() => fileInputRef.current?.click()}
                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                Выбрать файл
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept=".txt,.docx,.docm,.dotx,.dotm,.pdf,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                multiple
                onChange={handleFileInput}
                className="hidden"
              />
            </div>
            
            <p className="text-gray-500 text-sm">
              Поддерживаются форматы: .txt, .docx, .docm, .dotx, .dotm, .pdf
            </p>
          </div>
        </div>
      </div>

      {uploadedFiles.length > 0 && (
        <div className="bg-white rounded-2xl shadow-lg p-8">
          <h3 className="text-blue-900 mb-4">Загруженные файлы ({uploadedFiles.length})</h3>
          
          <div className="space-y-3">
            {uploadedFiles.map(file => (
              <div
                key={file.id}
                className="flex items-center justify-between p-4 bg-gray-50 rounded-lg border border-gray-200 hover:border-blue-300 transition-colors"
              >
                <div className="flex items-center gap-3 flex-1 min-w-0">
                  <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center flex-shrink-0">
                    <FileIcon className="w-5 h-5 text-blue-600" />
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <p className="text-gray-900 truncate">{file.name}</p>
                    <p className="text-gray-500 text-sm">
                      {formatFileSize(file.size)} • {file.uploadedAt.toLocaleTimeString('ru-RU')}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <CheckCircle className="w-5 h-5 text-green-500 flex-shrink-0" />
                  <button
                    onClick={() => handleRemoveFile(file.id)}
                    className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {showProcessingModal && (
        <ProcessingModal
          fileName={currentFileName}
          onClose={() => setShowProcessingModal(false)}
          onSubmit={handleProcessingSubmit}
          isLoading={isProcessing}
          fragmentsSent={fragmentsSent}
        />
      )}

      {showResultModal && (
        <ResultModal
          markdown={resultMarkdown}
          onClose={() => setShowResultModal(false)}
          isLoading={isProcessing}
        />
      )}
    </div>
  );
}
