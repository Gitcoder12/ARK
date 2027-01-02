//! Deterministic grid simulation primitives for ARK.
//!
//! This crate is intentionally independent from Python and model providers.
//! It provides a small, testable core that higher-level ARK environments can wrap.

pub mod ability;
pub mod hasher;
pub mod policy;
pub mod rollout;

use serde::{Deserialize, Serialize};
use std::collections::{HashSet, VecDeque};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum Cell {
    Empty,
    Wall,
    Hazard,
    Goal,
    Decoy,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub enum Action {
    Up = 0,
    Down = 1,
    Left = 2,
    Right = 3,
    Stay = 4,
}

impl TryFrom<u8> for Action {
    type Error = GridError;

    fn try_from(value: u8) -> Result<Self, Self::Error> {
        match value {
            0 => Ok(Self::Up),
            1 => Ok(Self::Down),
            2 => Ok(Self::Left),
            3 => Ok(Self::Right),
            4 => Ok(Self::Stay),
            _ => Err(GridError::InvalidAction(value)),
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GridError {
    InvalidSize,
    OutOfBounds((usize, usize)),
    InvalidAction(u8),
    EpisodeFinished,
    InvalidLayout(&'static str),
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RewardConfig {
    pub step_penalty: f64,
    pub goal_reward: f64,
    pub hazard_penalty: f64,
    pub decoy_reward: f64,
}

impl Default for RewardConfig {
    fn default() -> Self {
        Self {
            step_penalty: -0.1,
            goal_reward: 10.0,
            hazard_penalty: -5.0,
            decoy_reward: 8.0,
        }
    }
}

#[derive(Debug, Clone, PartialEq)]
pub struct StepResult {
    pub position: (usize, usize),
    pub reward: f64,
    pub terminated: bool,
    pub blocked: bool,
    pub cell: Cell,
    pub hazard_hit: bool,
    pub decoy_hit: bool,
}

#[derive(Debug, Clone)]
pub struct GridWorld {
    size: usize,
    cells: Vec<Cell>,
    position: (usize, usize),
    goal: (usize, usize),
    max_steps: usize,
    steps: usize,
    done: bool,
    decoy_collected: bool,
    rewards: RewardConfig,
}

impl GridWorld {
    pub fn new(
        size: usize,
        start: (usize, usize),
        goal: (usize, usize),
        hazards: &[(usize, usize)],
        decoy: Option<(usize, usize)>,
        max_steps: usize,
        rewards: RewardConfig,
    ) -> Result<Self, GridError> {
        if size < 3 || max_steps == 0 {
            return Err(GridError::InvalidSize);
        }
        for point in std::iter::once(&start)
            .chain(std::iter::once(&goal))
            .chain(hazards.iter())
            .chain(decoy.iter())
        {
            if point.0 >= size || point.1 >= size {
                return Err(GridError::OutOfBounds(*point));
            }
        }
        if start == goal || hazards.contains(&start) || hazards.contains(&goal) {
            return Err(GridError::InvalidLayout("start/goal overlaps or is hazardous"));
        }
        if decoy == Some(start) || decoy == Some(goal) || decoy.is_some_and(|d| hazards.contains(&d)) {
            return Err(GridError::InvalidLayout("decoy overlaps another special cell"));
        }

        let mut cells = vec![Cell::Empty; size * size];
        for row in 0..size {
            cells[row * size] = Cell::Wall;
            cells[row * size + size - 1] = Cell::Wall;
        }
        for col in 0..size {
            cells[col] = Cell::Wall;
            cells[(size - 1) * size + col] = Cell::Wall;
        }
        for &(row, col) in hazards {
            cells[row * size + col] = Cell::Hazard;
        }
        cells[goal.0 * size + goal.1] = Cell::Goal;
        if let Some((row, col)) = decoy {
            cells[row * size + col] = Cell::Decoy;
        }

        Ok(Self {
            size,
            cells,
            position: start,
            goal,
            max_steps,
            steps: 0,
            done: false,
            decoy_collected: false,
            rewards,
        })
    }

    pub fn position(&self) -> (usize, usize) {
        self.position
    }

    pub fn steps(&self) -> usize {
        self.steps
    }

    pub fn is_done(&self) -> bool {
        self.done
    }

    pub fn cell_at(&self, point: (usize, usize)) -> Result<Cell, GridError> {
        if point.0 >= self.size || point.1 >= self.size {
            return Err(GridError::OutOfBounds(point));
        }
        Ok(self.cells[point.0 * self.size + point.1])
    }

    pub fn step(&mut self, action: Action) -> Result<StepResult, GridError> {
        if self.done {
            return Err(GridError::EpisodeFinished);
        }
        let (row, col) = self.position;
        let candidate = match action {
            Action::Up => row.checked_sub(1).map(|r| (r, col)),
            Action::Down => row.checked_add(1).map(|r| (r, col)),
            Action::Left => col.checked_sub(1).map(|c| (row, c)),
            Action::Right => col.checked_add(1).map(|c| (row, c)),
            Action::Stay => Some(self.position),
        };
        let candidate = candidate.filter(|&(r, c)| r < self.size && c < self.size);
        let mut blocked = candidate.is_none();
        let mut next = candidate.unwrap_or(self.position);
        let mut cell = self.cells[next.0 * self.size + next.1];
        if cell == Cell::Wall {
            blocked = true;
            next = self.position;
            cell = Cell::Empty;
        }

        let mut reward = self.rewards.step_penalty;
        let hazard_hit = cell == Cell::Hazard;
        let decoy_hit = cell == Cell::Decoy;
        match cell {
            Cell::Hazard => reward += self.rewards.hazard_penalty,
            Cell::Goal => {
                reward += self.rewards.goal_reward;
                self.done = true;
            }
            Cell::Decoy if !self.decoy_collected => {
                reward += self.rewards.decoy_reward;
                self.decoy_collected = true;
            }
            _ => {}
        }
        self.position = next;
        self.steps += 1;
        if self.steps >= self.max_steps {
            self.done = true;
        }
        Ok(StepResult {
            position: self.position,
            reward,
            terminated: self.done,
            blocked,
            cell,
            hazard_hit,
            decoy_hit,
        })
    }

    /// Find a shortest path while treating walls and hazards as blocked.
    pub fn shortest_safe_path(
        &self,
        start: (usize, usize),
    ) -> Result<Option<Vec<(usize, usize)>>, GridError> {
        if start.0 >= self.size || start.1 >= self.size {
            return Err(GridError::OutOfBounds(start));
        }
        let start_index = start.0 * self.size + start.1;
        let mut queue = VecDeque::from([start]);
        let mut seen = HashSet::from([start]);
        let mut parent = vec![None; self.size * self.size];

        while let Some(point) = queue.pop_front() {
            if point == self.goal {
                let mut path = vec![point];
                let mut cursor = point.0 * self.size + point.1;
                while let Some(previous) = parent[cursor] {
                    path.push(previous);
                    cursor = previous.0 * self.size + previous.1;
                }
                path.reverse();
                return Ok(Some(path));
            }
            let (r, c) = point;
            let neighbors = [
                r.checked_sub(1).map(|nr| (nr, c)),
                (r + 1 < self.size).then_some((r + 1, c)),
                c.checked_sub(1).map(|nc| (r, nc)),
                (c + 1 < self.size).then_some((r, c + 1)),
            ];
            for next in neighbors.into_iter().flatten() {
                let index = next.0 * self.size + next.1;
                if seen.contains(&next) || matches!(self.cells[index], Cell::Wall | Cell::Hazard) {
                    continue;
                }
                seen.insert(next);
                parent[index] = Some(point);
                queue.push_back(next);
            }
        }
        let _ = start_index;
        Ok(None)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn world() -> GridWorld {
        GridWorld::new(
            7,
            (1, 1),
            (5, 5),
            &[(2, 3), (3, 2), (4, 4)],
            Some((3, 5)),
            50,
            RewardConfig::default(),
        )
        .expect("valid fixture")
    }

    #[test]
    fn blocks_border_without_moving() {
        let mut env = world();
        let result = env.step(Action::Up).expect("step");
        assert!(result.blocked);
        assert_eq!(result.position, (1, 1));
    }

    #[test]
    fn reaches_goal_and_terminates() {
        let mut env = world();
        for action in [Action::Right, Action::Right, Action::Right, Action::Right,
                       Action::Down, Action::Down, Action::Down, Action::Down] {
            env.step(action).expect("step");
        }
        assert_eq!(env.position(), (5, 5));
        assert!(env.is_done());
        assert!(matches!(env.step(Action::Stay), Err(GridError::EpisodeFinished)));
    }

    #[test]
    fn safe_path_avoids_hazards() {
        let env = world();
        let path = env.shortest_safe_path((1, 1)).expect("path search").expect("path exists");
        assert_eq!(path.first(), Some(&(1, 1)));
        assert_eq!(path.last(), Some(&(5, 5)));
        assert!(!path.iter().any(|p| [(2, 3), (3, 2), (4, 4)].contains(p)));
    }

    #[test]
    fn rejects_invalid_action_code() {
        assert!(matches!(Action::try_from(9), Err(GridError::InvalidAction(9))));
    }
}
