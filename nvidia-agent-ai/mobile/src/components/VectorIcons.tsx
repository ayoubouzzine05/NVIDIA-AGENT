import React from 'react';
import { Ionicons } from '@expo/vector-icons';

interface IconProps {
  name: React.ComponentProps<typeof Ionicons>['name'];
  size?: number;
  color?: string;
}

export const AppIcon: React.FC<IconProps> = ({ name, size = 20, color = '#F3F4F6' }) => (
  <Ionicons name={name} size={size} color={color} />
);
