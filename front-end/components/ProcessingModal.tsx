import { useState } from 'react';
import { X, CheckCircle, ChevronDown, ChevronUp, Loader2 } from 'lucide-react';

interface ProcessingModalProps {
  fileName: string;
  onClose: () => void;
  onSubmit: (processingType: string, options: ProcessingOptions) => void;
  isLoading: boolean;
  fragmentsSent?: number;
}

interface ProcessingOptions {
  style?: string;
  showInfluentialParts?: boolean;
  timeLimit?: number;
}

export function ProcessingModal({ fileName, onClose, onSubmit, isLoading, fragmentsSent }: ProcessingModalProps) {
  const [processingType, setProcessingType] = useState<string>('legal');
  
  // Дополнительные параметры
  const [selectedStyle, setSelectedStyle] = useState<string>('technical');
  const [showInfluentialParts, setShowInfluentialParts] = useState(false);
  const [enableTimeLimit, setEnableTimeLimit] = useState(false);
  const [timeLimit, setTimeLimit] = useState<number>(5);

  const handleSubmit = () => {
    const options: ProcessingOptions = {};
    
    if (processingType === 'styled') {
      if (selectedStyle) options.style = selectedStyle;
    }

    if (showInfluentialParts) {
      options.showInfluentialParts = true;
    }
    if (enableTimeLimit && processingType === 'quick') {
      options.timeLimit = timeLimit;
    }
    
    onSubmit(processingType, options);
  };

  const showAdditionalOptions = processingType === 'styled' || processingType === 'quick';

  return (
    <div className="fixed inset-0 bg-black bg-opacity-60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-y-auto relative">
        <button
          onClick={onClose}
          className="absolute top-6 right-6 p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors z-10"
        >
          <X className="w-6 h-6" />
        </button>

        <div className="p-8">
          {/* Заголовок */}
          <div className="text-center mb-8">
            <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <CheckCircle className="w-10 h-10 text-green-600" />
            </div>
            <h2 className="text-blue-900 mb-2">Файл успешно загружен</h2>
            <p className="text-gray-600">
              Файл <span className="text-blue-600">{fileName}</span> корректен и готов к обработке
            </p>
          </div>

          {isLoading && typeof fragmentsSent === 'number' && (
            <div className="mb-6 rounded-xl bg-blue-50 p-4 border border-blue-200 text-sm text-gray-700">
              Передано фрагментов: <span className="font-semibold">{fragmentsSent}</span>
            </div>
          )}

          {/* Основные варианты меню */}
          <div className="mb-8">
            <h3 className="text-blue-900 mb-4">Выберите тип обработки</h3>
            
            <div className="space-y-3">
              <label className="flex items-start gap-3 p-4 border-2 rounded-xl cursor-pointer transition-all hover:border-blue-300 hover:bg-blue-50" 
                     style={{ borderColor: processingType === 'legal' ? '#2563eb' : '#e5e7eb' }}>
                <input
                  type="radio"
                  name="processingType"
                  value="legal"
                  checked={processingType === 'legal'}
                  onChange={(e) => setProcessingType(e.target.value)}
                  className="mt-1 w-4 h-4 text-blue-600"
                />
                <div className="flex-1">
                  <div className="text-gray-900 mb-1">Юридическая суммаризация</div>
                  <p className="text-gray-600 text-sm">
                    Извлечение фактов из юридического текста с высокой точностью
                  </p>
                </div>
              </label>

              {/* Стилистическая суммаризация */}
              <label className="flex items-start gap-3 p-4 border-2 rounded-xl cursor-pointer transition-all hover:border-blue-300 hover:bg-blue-50"
                     style={{ borderColor: processingType === 'styled' ? '#2563eb' : '#e5e7eb' }}>
                <input
                  type="radio"
                  name="processingType"
                  value="styled"
                  checked={processingType === 'styled'}
                  onChange={(e) => setProcessingType(e.target.value)}
                  className="mt-1 w-4 h-4 text-blue-600"
                />
                <div className="flex-1">
                  <div className="text-gray-900 mb-1">Стилистическая суммаризация</div>
                  <p className="text-gray-600 text-sm">
                    Суммаризация в заданном стиле (неформальный или технический)
                  </p>
                </div>
              </label>

              {/* Быстрая краткая суммаризация */}
              <label className="flex items-start gap-3 p-4 border-2 rounded-xl cursor-pointer transition-all hover:border-blue-300 hover:bg-blue-50"
                     style={{ borderColor: processingType === 'quick' ? '#2563eb' : '#e5e7eb' }}>
                <input
                  type="radio"
                  name="processingType"
                  value="quick"
                  checked={processingType === 'quick'}
                  onChange={(e) => setProcessingType(e.target.value)}
                  className="mt-1 w-4 h-4 text-blue-600"
                />
                <div className="flex-1">
                  <div className="text-gray-900 mb-1">Быстрая краткая суммаризация</div>
                  <p className="text-gray-600 text-sm">
                    Краткий вывод с ограничением по времени токенов
                  </p>
                </div>
              </label>

            </div>
          </div>

          {/* Дополнительные параметры */}
          {showAdditionalOptions && (
            <div className="mb-8 p-6 bg-blue-50 rounded-xl border border-blue-200">
              <h3 className="text-blue-900 mb-4">Дополнительные параметры</h3>
              {isLoading && typeof fragmentsSent === 'number' && (
                <div className="rounded-xl bg-white p-4 border border-blue-200 text-sm text-gray-700 mb-4">
                  Передано фрагментов: <span className="font-semibold">{fragmentsSent}</span>
                </div>
              )}
              <div className="space-y-4">
                {/* Стиль суммаризации */}
                {processingType === 'styled' && (
                  <div>
                    <div>
                      <div className="text-gray-900 mb-2">Выберите стиль суммаризации</div>
                      <div className="grid grid-cols-2 gap-3">
                        <label className="flex items-center gap-2 cursor-pointer rounded-xl border p-3 hover:border-blue-300 hover:bg-white bg-white">
                          <input
                            type="radio"
                            name="style"
                            value="casual"
                            checked={selectedStyle === 'casual'}
                            onChange={(e) => setSelectedStyle(e.target.value)}
                            className="w-4 h-4 text-blue-600"
                          />
                          <span className="text-gray-700">Неформальный</span>
                        </label>
                        <label className="flex items-center gap-2 cursor-pointer rounded-xl border p-3 hover:border-blue-300 hover:bg-white bg-white">
                          <input
                            type="radio"
                            name="style"
                            value="technical"
                            checked={selectedStyle === 'technical'}
                            onChange={(e) => setSelectedStyle(e.target.value)}
                            className="w-4 h-4 text-blue-600"
                          />
                          <span className="text-gray-700">Технический</span>
                        </label>
                      </div>
                    </div>
                  </div>
                )}

                {processingType === 'quick' && (
                  <>
                    <label className="flex items-start gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={showInfluentialParts}
                        onChange={(e) => setShowInfluentialParts(e.target.checked)}
                        className="mt-0.5 w-5 h-5 text-blue-600 rounded"
                      />
                      <div className="flex-1">
                        <span className="text-gray-900 block">Выделить важные фрагменты ответа жирным</span>
                        <p className="text-gray-600 text-sm mt-1">
                          Модель отметит самые важные части итоговой суммаризации жирным шрифтом
                        </p>
                      </div>
                    </label>

                    <div className="mt-6">
                      <label className="flex items-start gap-3 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={enableTimeLimit}
                          onChange={(e) => setEnableTimeLimit(e.target.checked)}
                          className="mt-0.5 w-5 h-5 text-blue-600 rounded"
                        />
                        <div className="flex-1">
                          <span className="text-gray-900 block">Ограничение времени чтения</span>
                          <p className="text-gray-600 text-sm mt-1">
                            Установите, за сколько минут должна быть адаптирована суммаризация
                          </p>
                        </div>
                      </label>

                      {enableTimeLimit && (
                        <div className="mt-3 ml-8 flex items-center gap-3">
                          <input
                            type="range"
                            min="1"
                            max="30"
                            value={timeLimit}
                            onChange={(e) => setTimeLimit(parseInt(e.target.value))}
                            className="flex-1 h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                          />
                          <span className="text-gray-900 min-w-[80px]">{timeLimit} мин</span>
                        </div>
                      )}
                    </div>
                  </>
                )}

                {processingType === 'styled' && (
                  <>
                    <label className="flex items-start gap-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={showInfluentialParts}
                        onChange={(e) => setShowInfluentialParts(e.target.checked)}
                        className="mt-0.5 w-5 h-5 text-blue-600 rounded"
                      />
                      <div className="flex-1">
                        <span className="text-gray-900 block">Отображение влиятельных участков текста</span>
                        <p className="text-gray-600 text-sm mt-1">
                          Показать участки текста, оказавшие наибольшее влияние на итоговый результат
                        </p>
                      </div>
                    </label>

                  </>
                )}
              </div>
            </div>
          )}

          {/* Кнопки действий */}
          <div className="flex gap-3 justify-end">
            <button
              onClick={onClose}
              className="px-6 py-3 text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Отмена
            </button>
            <button
              onClick={handleSubmit}
              disabled={isLoading}
              className={`px-6 py-3 rounded-lg transition-colors text-white ${isLoading ? 'bg-blue-400 cursor-not-allowed' : 'bg-blue-600 hover:bg-blue-700'}`}
            >
              {isLoading ? (
                <span className="inline-flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Обработка...
                </span>
              ) : (
                'Начать обработку'
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
