import { useCallback, useState } from 'react';
import {
  ClientRoomLane,
  markLeadershipFeatureSeen,
  openChatImmediately,
  readTelegramInitData,
  requestClientRoom,
} from '../lib/clientChat';

interface UseClientRoomOptions {
  initData?: string;
  onHapticImpact: (style?: 'light' | 'medium' | 'heavy') => void;
  onHapticSuccess: () => void;
  onToast: (message: string) => void;
}

export function useClientRoom({
  initData: initDataProp,
  onHapticImpact,
  onHapticSuccess,
  onToast,
}: UseClientRoomOptions) {
  const [loadingLane, setLoadingLane] = useState<ClientRoomLane | null>(null);

  const openRoom = useCallback(
    async (lane: ClientRoomLane) => {
      const initData = initDataProp || readTelegramInitData();
      onHapticImpact('medium');
      setLoadingLane(lane);
      try {
        const result = await requestClientRoom(lane, initData);
        if (!result.ok) {
          onHapticImpact('heavy');
          onToast(result.message);
          return;
        }
        markLeadershipFeatureSeen();
        onHapticSuccess();
        openChatImmediately(result.botUrl);
      } finally {
        setLoadingLane(null);
      }
    },
    [initDataProp, onHapticImpact, onHapticSuccess, onToast],
  );

  return { openRoom, loadingLane };
}