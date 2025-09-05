import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  TextInput,
  Image,
  SafeAreaView,
  ActivityIndicator,
  Alert,
  RefreshControl,
  Modal,
  Dimensions
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { StatusBar } from 'expo-status-bar';

const { width, height } = Dimensions.get('window');
const EXPO_PUBLIC_BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Game {
  id: string;
  name: string;
  category: string;
  description: string;
  icon: string;
  game_type: string;
  difficulty: string;
  config: any;
}

interface Category {
  name: string;
  count: number;
}

interface GameStats {
  total_games: number;
  total_scores: number;
  total_categories: number;
  games_by_category: { [key: string]: number };
  games_by_type: { [key: string]: number };
}

export default function MobileGamesHub() {
  const [games, setGames] = useState<Game[]>([]);
  const [filteredGames, setFilteredGames] = useState<Game[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [selectedDifficulty, setSelectedDifficulty] = useState<string>('All');
  const [categories, setCategories] = useState<Category[]>([]);
  const [stats, setStats] = useState<GameStats | null>(null);
  const [gameModalVisible, setGameModalVisible] = useState(false);
  const [selectedGame, setSelectedGame] = useState<Game | null>(null);
  const [filterModalVisible, setFilterModalVisible] = useState(false);

  const difficulties = ['All', 'easy', 'medium', 'hard', 'expert'];
  const categoryList = ['All', 'Memory', 'Puzzle', 'Arcade', 'Word', 'Math', 'Strategy', 'Card'];

  useEffect(() => {
    initializeGames();
  }, []);

  useEffect(() => {
    filterGames();
  }, [games, searchQuery, selectedCategory, selectedDifficulty]);

  const initializeGames = async () => {
    try {
      setLoading(true);
      
      // Initialize games if needed
      await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/initialize-games`, {
        method: 'POST',
      });
      
      // Fetch games
      await fetchGames();
      await fetchStats();
      
    } catch (error) {
      console.error('Error initializing games:', error);
      Alert.alert('Error', 'Failed to load games. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const fetchGames = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/games?limit=1000`);
      const data = await response.json();
      setGames(data);
    } catch (error) {
      console.error('Error fetching games:', error);
    }
  };

  const fetchStats = async () => {
    try {
      const response = await fetch(`${EXPO_PUBLIC_BACKEND_URL}/api/stats`);
      const data = await response.json();
      setStats(data);
      
      // Create categories from stats
      const cats: Category[] = Object.entries(data.games_by_category).map(([name, count]) => ({
        name,
        count: count as number
      }));
      setCategories(cats);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const filterGames = () => {
    let filtered = games;

    // Search filter
    if (searchQuery) {
      filtered = filtered.filter(game =>
        game.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        game.description.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }

    // Category filter
    if (selectedCategory !== 'All') {
      filtered = filtered.filter(game => game.category === selectedCategory);
    }

    // Difficulty filter
    if (selectedDifficulty !== 'All') {
      filtered = filtered.filter(game => game.difficulty === selectedDifficulty);
    }

    setFilteredGames(filtered);
  };

  const onRefresh = async () => {
    setRefreshing(true);
    await fetchGames();
    await fetchStats();
    setRefreshing(false);
  };

  const openGame = (game: Game) => {
    setSelectedGame(game);
    setGameModalVisible(true);
  };

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty.toLowerCase()) {
      case 'easy': return '#4CAF50';
      case 'medium': return '#FF9800';
      case 'hard': return '#F44336';
      case 'expert': return '#9C27B0';
      default: return '#607D8B';
    }
  };

  const getCategoryIcon = (category: string) => {
    switch (category.toLowerCase()) {
      case 'memory': return 'brain-outline';
      case 'puzzle': return 'extension-puzzle-outline';
      case 'arcade': return 'game-controller-outline';
      case 'word': return 'text-outline';
      case 'math': return 'calculator-outline';
      case 'strategy': return 'chess-king-outline';
      case 'card': return 'card-outline';
      default: return 'game-controller-outline';
    }
  };

  const renderGameCard = ({ item }: { item: Game }) => (
    <TouchableOpacity
      style={styles.gameCard}
      onPress={() => openGame(item)}
      activeOpacity={0.7}
    >
      <View style={styles.gameIconContainer}>
        <Image
          source={{ uri: item.icon }}
          style={styles.gameIcon}
          resizeMode="contain"
        />
        <View style={[styles.difficultyBadge, { backgroundColor: getDifficultyColor(item.difficulty) }]}>
          <Text style={styles.difficultyText}>{item.difficulty.charAt(0).toUpperCase()}</Text>
        </View>
      </View>
      
      <View style={styles.gameInfo}>
        <Text style={styles.gameName} numberOfLines={1}>{item.name}</Text>
        <Text style={styles.gameDescription} numberOfLines={2}>{item.description}</Text>
        
        <View style={styles.gameMetadata}>
          <View style={styles.categoryTag}>
            <Ionicons 
              name={getCategoryIcon(item.category) as any} 
              size={12} 
              color="#666" 
            />
            <Text style={styles.categoryText}>{item.category}</Text>
          </View>
          <Text style={styles.gameType}>{item.game_type}</Text>
        </View>
      </View>
    </TouchableOpacity>
  );

  const renderCategoryChip = (category: string) => (
    <TouchableOpacity
      key={category}
      style={[
        styles.categoryChip,
        selectedCategory === category && styles.selectedCategoryChip
      ]}
      onPress={() => setSelectedCategory(category)}
    >
      <Text style={[
        styles.categoryChipText,
        selectedCategory === category && styles.selectedCategoryChipText
      ]}>
        {category}
      </Text>
    </TouchableOpacity>
  );

  const renderHeader = () => (
    <View style={styles.header}>
      <View style={styles.titleContainer}>
        <Ionicons name="game-controller" size={32} color="#6366F1" />
        <Text style={styles.title}>Games Hub</Text>
      </View>
      
      {stats && (
        <View style={styles.statsContainer}>
          <View style={styles.statItem}>
            <Text style={styles.statNumber}>{stats.total_games}</Text>
            <Text style={styles.statLabel}>Games</Text>
          </View>
          <View style={styles.statItem}>
            <Text style={styles.statNumber}>{Object.keys(stats.games_by_category).length}</Text>
            <Text style={styles.statLabel}>Categories</Text>
          </View>
          <View style={styles.statItem}>
            <Text style={styles.statNumber}>{stats.total_scores}</Text>
            <Text style={styles.statLabel}>Scores</Text>
          </View>
        </View>
      )}
    </View>
  );

  const renderSearchAndFilters = () => (
    <View style={styles.searchContainer}>
      <View style={styles.searchBox}>
        <Ionicons name="search" size={20} color="#666" />
        <TextInput
          style={styles.searchInput}
          placeholder="Search games..."
          value={searchQuery}
          onChangeText={setSearchQuery}
          placeholderTextColor="#999"
        />
        <TouchableOpacity
          onPress={() => setFilterModalVisible(true)}
          style={styles.filterButton}
        >
          <Ionicons name="options" size={20} color="#6366F1" />
        </TouchableOpacity>
      </View>
      
      <View style={styles.categoryChips}>
        {categoryList.map(renderCategoryChip)}
      </View>
      
      <View style={styles.resultsInfo}>
        <Text style={styles.resultsText}>
          {filteredGames.length} games found
        </Text>
      </View>
    </View>
  );

  if (loading) {
    return (
      <SafeAreaView style={styles.container}>
        <StatusBar style="dark" />
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#6366F1" />
          <Text style={styles.loadingText}>Loading Games...</Text>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar style="dark" />
      
      <FlatList
        data={filteredGames}
        renderItem={renderGameCard}
        keyExtractor={(item) => item.id}
        numColumns={2}
        contentContainerStyle={styles.gamesList}
        ListHeaderComponent={
          <View>
            {renderHeader()}
            {renderSearchAndFilters()}
          </View>
        }
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            colors={['#6366F1']}
          />
        }
        showsVerticalScrollIndicator={false}
      />

      {/* Game Detail Modal */}
      <Modal
        animationType="slide"
        transparent={true}
        visible={gameModalVisible}
        onRequestClose={() => setGameModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.gameModal}>
            {selectedGame && (
              <>
                <View style={styles.modalHeader}>
                  <Image
                    source={{ uri: selectedGame.icon }}
                    style={styles.modalIcon}
                    resizeMode="contain"
                  />
                  <View style={styles.modalTitleContainer}>
                    <Text style={styles.modalTitle}>{selectedGame.name}</Text>
                    <Text style={styles.modalCategory}>{selectedGame.category}</Text>
                  </View>
                  <TouchableOpacity
                    onPress={() => setGameModalVisible(false)}
                    style={styles.closeButton}
                  >
                    <Ionicons name="close" size={24} color="#666" />
                  </TouchableOpacity>
                </View>
                
                <Text style={styles.modalDescription}>{selectedGame.description}</Text>
                
                <View style={styles.modalDetails}>
                  <View style={styles.detailRow}>
                    <Text style={styles.detailLabel}>Type:</Text>
                    <Text style={styles.detailValue}>{selectedGame.game_type}</Text>
                  </View>
                  <View style={styles.detailRow}>
                    <Text style={styles.detailLabel}>Difficulty:</Text>
                    <View style={[
                      styles.difficultyBadge,
                      { backgroundColor: getDifficultyColor(selectedGame.difficulty) }
                    ]}>
                      <Text style={styles.difficultyText}>{selectedGame.difficulty}</Text>
                    </View>
                  </View>
                </View>
                
                <TouchableOpacity
                  style={styles.playButton}
                  onPress={() => {
                    setGameModalVisible(false);
                    Alert.alert('Coming Soon!', 'Game engine is being developed. Stay tuned!');
                  }}
                >
                  <Ionicons name="play" size={24} color="white" />
                  <Text style={styles.playButtonText}>Play Game</Text>
                </TouchableOpacity>
              </>
            )}
          </View>
        </View>
      </Modal>

      {/* Filter Modal */}
      <Modal
        animationType="slide"
        transparent={true}
        visible={filterModalVisible}
        onRequestClose={() => setFilterModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.filterModal}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Filters</Text>
              <TouchableOpacity
                onPress={() => setFilterModalVisible(false)}
                style={styles.closeButton}
              >
                <Ionicons name="close" size={24} color="#666" />
              </TouchableOpacity>
            </View>
            
            <View style={styles.filterSection}>
              <Text style={styles.filterSectionTitle}>Difficulty</Text>
              <View style={styles.filterOptions}>
                {difficulties.map((difficulty) => (
                  <TouchableOpacity
                    key={difficulty}
                    style={[
                      styles.filterOption,
                      selectedDifficulty === difficulty && styles.selectedFilterOption
                    ]}
                    onPress={() => setSelectedDifficulty(difficulty)}
                  >
                    <Text style={[
                      styles.filterOptionText,
                      selectedDifficulty === difficulty && styles.selectedFilterOptionText
                    ]}>
                      {difficulty}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            </View>
            
            <TouchableOpacity
              style={styles.applyFiltersButton}
              onPress={() => setFilterModalVisible(false)}
            >
              <Text style={styles.applyFiltersText}>Apply Filters</Text>
            </TouchableOpacity>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f8fafc',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
  },
  loadingText: {
    marginTop: 16,
    fontSize: 16,
    color: '#666',
  },
  header: {
    padding: 20,
    backgroundColor: 'white',
    borderBottomWidth: 1,
    borderBottomColor: '#e2e8f0',
  },
  titleContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    marginLeft: 12,
    color: '#1e293b',
  },
  statsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  statItem: {
    alignItems: 'center',
  },
  statNumber: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#6366F1',
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  searchContainer: {
    padding: 16,
    backgroundColor: 'white',
  },
  searchBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#f1f5f9',
    borderRadius: 12,
    paddingHorizontal: 16,
    marginBottom: 16,
  },
  searchInput: {
    flex: 1,
    height: 48,
    marginLeft: 12,
    fontSize: 16,
  },
  filterButton: {
    padding: 8,
  },
  categoryChips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 12,
  },
  categoryChip: {
    backgroundColor: '#f1f5f9',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 20,
    marginRight: 8,
    marginBottom: 8,
  },
  selectedCategoryChip: {
    backgroundColor: '#6366F1',
  },
  categoryChipText: {
    fontSize: 12,
    color: '#666',
  },
  selectedCategoryChipText: {
    color: 'white',
  },
  resultsInfo: {
    alignItems: 'center',
  },
  resultsText: {
    fontSize: 14,
    color: '#666',
  },
  gamesList: {
    padding: 16,
  },
  gameCard: {
    flex: 1,
    margin: 8,
    backgroundColor: 'white',
    borderRadius: 12,
    padding: 16,
    shadowColor: '#000',
    shadowOffset: {
      width: 0,
      height: 2,
    },
    shadowOpacity: 0.1,
    shadowRadius: 3.84,
    elevation: 5,
  },
  gameIconContainer: {
    position: 'relative',
    alignItems: 'center',
    marginBottom: 12,
  },
  gameIcon: {
    width: 48,
    height: 48,
  },
  difficultyBadge: {
    position: 'absolute',
    top: -4,
    right: -4,
    width: 20,
    height: 20,
    borderRadius: 10,
    justifyContent: 'center',
    alignItems: 'center',
  },
  difficultyText: {
    fontSize: 10,
    fontWeight: 'bold',
    color: 'white',
  },
  gameInfo: {
    flex: 1,
  },
  gameName: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#1e293b',
    marginBottom: 4,
  },
  gameDescription: {
    fontSize: 12,
    color: '#666',
    marginBottom: 8,
    lineHeight: 16,
  },
  gameMetadata: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  categoryTag: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  categoryText: {
    fontSize: 10,
    color: '#666',
    marginLeft: 4,
  },
  gameType: {
    fontSize: 10,
    color: '#6366F1',
    textTransform: 'capitalize',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  gameModal: {
    width: width - 32,
    backgroundColor: 'white',
    borderRadius: 16,
    padding: 24,
    maxHeight: height * 0.8,
  },
  filterModal: {
    width: width - 32,
    backgroundColor: 'white',
    borderRadius: 16,
    padding: 24,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
  },
  modalIcon: {
    width: 48,
    height: 48,
    marginRight: 16,
  },
  modalTitleContainer: {
    flex: 1,
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#1e293b',
  },
  modalCategory: {
    fontSize: 14,
    color: '#666',
  },
  closeButton: {
    padding: 8,
  },
  modalDescription: {
    fontSize: 16,
    color: '#666',
    lineHeight: 24,
    marginBottom: 24,
  },
  modalDetails: {
    marginBottom: 24,
  },
  detailRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  detailLabel: {
    fontSize: 16,
    color: '#666',
  },
  detailValue: {
    fontSize: 16,
    fontWeight: '500',
    color: '#1e293b',
  },
  playButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#6366F1',
    borderRadius: 12,
    padding: 16,
  },
  playButtonText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: 'white',
    marginLeft: 8,
  },
  filterSection: {
    marginBottom: 24,
  },
  filterSectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#1e293b',
    marginBottom: 12,
  },
  filterOptions: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  filterOption: {
    backgroundColor: '#f1f5f9',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
    marginRight: 8,
    marginBottom: 8,
  },
  selectedFilterOption: {
    backgroundColor: '#6366F1',
  },
  filterOptionText: {
    fontSize: 14,
    color: '#666',
  },
  selectedFilterOptionText: {
    color: 'white',
  },
  applyFiltersButton: {
    backgroundColor: '#6366F1',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
  },
  applyFiltersText: {
    fontSize: 16,
    fontWeight: 'bold',
    color: 'white',
  },
});