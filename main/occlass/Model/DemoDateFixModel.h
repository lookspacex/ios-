#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface DemoDateFixModel : NSObject
@property (nonatomic, strong) NSDate * createdAt;

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary;
- (instancetype)initWithDictionary:(NSDictionary *)dictionary;

@end

NS_ASSUME_NONNULL_END
