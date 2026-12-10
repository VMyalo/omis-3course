import { useCallback, useEffect, useState, type DependencyList } from "react";
import { getErrorMessage } from "../utils";

interface RequestState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
}

/**
 * Небольшой хук для загрузки данных: хранит состояние загрузки/ошибки
 * и позволяет перезагрузить данные через reload().
 */
export function useRequest<T>(factory: () => Promise<T>, deps: DependencyList) {
  const [state, setState] = useState<RequestState<T>>({
    data: null,
    error: null,
    loading: true,
  });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    let active = true;
    setState((prev) => ({ ...prev, loading: prev.data === null, error: null }));

    factory()
      .then((data) => {
        if (active) setState({ data, error: null, loading: false });
      })
      .catch((error: unknown) => {
        if (active) {
          setState((prev) => ({
            data: prev.data,
            error: getErrorMessage(error),
            loading: false,
          }));
        }
      });

    return () => {
      active = false;
    };
    // factory намеренно не указывается в зависимостях: вызывающий код
    // передаёт список deps, который определяет, когда нужно обновить данные.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce]);

  const reload = useCallback(() => setNonce((value) => value + 1), []);

  return { ...state, reload };
}
