import { PrismaClient } from '@prisma/client';
import bcrypt from 'bcryptjs';

const prisma = new PrismaClient();

async function main() {
  console.log('Start seeding...');

  // 1. Create Demo User
  const passwordHash = await bcrypt.hash('password123', 10);
  const demoUser = await prisma.user.upsert({
    where: { email: 'demo@chessnova.ai' },
    update: {},
    create: {
      email: 'demo@chessnova.ai',
      name: 'Grandmaster Candidate',
      passwordHash,
      rating: 1845,
      goalRating: 2000,
      role: 'player',
      profile: {
        create: {
          experienceLevel: 'Intermediate',
          goals: JSON.stringify(['Tactics', 'Calculation', 'Reduce Blunders']),
          preferredDuration: 30,
        }
      }
    },
  });
  console.log(`Created user with id: ${demoUser.id}`);

  // 2. Create Concept Mastery (for weakness radar)
  const concepts = [
    { concept: 'Tactics', accuracy: 0.8 },
    { concept: 'Calculation', accuracy: 0.65 },
    { concept: 'Opening', accuracy: 0.9 },
    { concept: 'Middlegame', accuracy: 0.7 },
    { concept: 'Endgame', accuracy: 0.85 },
    { concept: 'King Safety', accuracy: 0.6 },
  ];

  for (const c of concepts) {
    await prisma.conceptMastery.upsert({
      where: { userId_concept: { userId: demoUser.id, concept: c.concept } },
      update: {},
      create: {
        userId: demoUser.id,
        concept: c.concept,
        accuracy: c.accuracy,
      }
    });
  }

  // 3. Create a Demo Game
  const demoPgn = `[Event "Live Chess"]
[Site "Chess.com"]
[Date "2023.10.01"]
[White "DemoPlayer"]
[Black "Opponent"]
[Result "1-0"]
[WhiteElo "1800"]
[BlackElo "1750"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6 8. c3 O-O 9. h3 Na5 10. Bc2 c5 11. d4 Qc7 12. Nbd2 cxd4 13. cxd4 Bb7 14. d5 Rac8 15. Bd3 Nd7 16. b4 Nc4 17. Nxc4 bxc4 18. Bc2 a5 19. a3 Ra8 20. Bd2 axb4 21. axb4 Rxa1 22. Qxa1 Ra8 23. Qb2 Nb6 24. Ra1 Rxa1+ 25. Qxa1 h6 26. Qa7 Bd8 27. Be3 Nd7 28. Nd2 c3 29. Nb3 Bc8 30. Qxc7 Bxc7 31. b5 Nb6 32. Kf1 Bd7 33. Bd3 f5 34. f3 fxe4 35. fxe4 Kf7 1-0`;

  const game = await prisma.game.create({
    data: {
      userId: demoUser.id,
      pgn: demoPgn,
      source: 'chesscom',
      accuracy: 81.4,
      opening: 'Ruy Lopez: Morphy Defense',
      themesJson: JSON.stringify(['Back-Rank', 'Pins']),
    }
  });

  // Add a blunder move analysis for the demo
  await prisma.moveAnalysis.create({
    data: {
      gameId: game.id,
      ply: 24, // arbitrary move
      san: 'Nd5??',
      evalCp: -400,
      classification: 'blunder',
      tag: 'Back-Rank Vulnerability',
      comment: 'You left the e8 square undefended, opening a devastating back-rank pin.'
    }
  });
  console.log(`Created demo game`);

  // 4. Create 3 Dynamic Puzzles
  const puzzles = [
    {
      fen: 'r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 4 5',
      solutionMoves: 'O-O',
      theme: JSON.stringify(['Fork']),
      difficulty: 1400,
    },
    {
      fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', // dummy FEN
      solutionMoves: 'e4',
      theme: JSON.stringify(['Back-Rank']),
      difficulty: 1550,
    },
    {
      fen: 'r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 4 5', // dummy
      solutionMoves: 'd3',
      theme: JSON.stringify(['Overloaded Piece']),
      difficulty: 1600,
    }
  ];

  for (const p of puzzles) {
    await prisma.puzzle.create({ data: p });
  }
  console.log(`Created puzzles`);

  // 5. Master Game Library
  const masterGames = [
    {
      players: 'Kasparov vs. Karpov',
      year: 1985,
      event: 'World Championship',
      pgn: '[Event "WCh"]\n1. e4', // abbreviated
      themes: JSON.stringify(['Positional Play', 'Center Control']),
      annotations: 'Classic Sicilian Defense demonstration.'
    },
    {
      players: 'Fischer vs. Spassky',
      year: 1972,
      event: 'World Championship',
      pgn: '[Event "WCh"]\n1. c4', 
      themes: JSON.stringify(['Endgame Technique']),
      annotations: 'Fischer\'s mastery in the endgame.'
    },
    {
      players: 'Tal vs. Botvinnik',
      year: 1960,
      event: 'World Championship',
      pgn: '[Event "WCh"]\n1. e4',
      themes: JSON.stringify(['Sacrifice', 'Attacking']),
      annotations: 'Tal\'s incredible attacking game.'
    }
  ];

  for (const mg of masterGames) {
    await prisma.masterGame.create({ data: mg });
  }
  console.log(`Created master games`);

  console.log('Seeding finished.');
}

main()
  .then(async () => {
    await prisma.$disconnect();
  })
  .catch(async (e) => {
    console.error(e);
    await prisma.$disconnect();
    process.exit(1);
  });
