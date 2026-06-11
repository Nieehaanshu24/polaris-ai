import { useState, useEffect } from 'react';
import { get, set } from 'idb-keyval';

export function usePersistentState(key, initialValue) {
  const [state, setState] = useState(initialValue);
  const [isLoaded, setIsLoaded] = useState(false);

  // Load from IDB on mount
  useEffect(() => {
    get(key).then(val => {
      if (val !== undefined) {
        setState(val);
      }
      setIsLoaded(true);
    }).catch(err => {
      console.error(`Failed to load ${key} from IDB:`, err);
      setIsLoaded(true);
    });
  }, [key]);

  // Save to IDB on change (debounced)
  useEffect(() => {
    if (!isLoaded) return;
    const t = setTimeout(() => {
      set(key, state).catch(err => console.error(`Failed to save ${key} to IDB:`, err));
    }, 800);
    return () => clearTimeout(t);
  }, [key, state, isLoaded]);

  return [state, setState, isLoaded];
}
